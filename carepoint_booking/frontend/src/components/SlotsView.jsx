import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { fmtDateTime, fmtDay, fmtTime, groupByDay } from '../format'

export default function SlotsView({ notify }) {
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(true)
  const [service, setService] = useState('')
  const [selected, setSelected] = useState(null)
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      setSlots(await api('/slots'))
    } catch (err) {
      notify('err', err.message)
    } finally {
      setLoading(false)
    }
  }, [notify])

  useEffect(() => {
    load()
  }, [load])

  const services = useMemo(() => [...new Set(slots.map((s) => s.service_name))].sort(), [slots])
  const visible = service ? slots.filter((s) => s.service_name === service) : slots

  function select(slot) {
    setSelected(slot?.id ?? null)
    setNotes('')
  }

  async function book(slot) {
    setBusy(true)
    try {
      await api('/bookings', { method: 'POST', body: { slot_id: slot.id, notes: notes.trim() || null } })
      notify('ok', `Booked: ${slot.service_name} on ${fmtDateTime(slot.starts_at)}. You can see it under “My bookings”.`)
      select(null)
    } catch (err) {
      notify('err', err.message)
    } finally {
      setBusy(false)
      load()
    }
  }

  return (
    <section>
      <div className="toolbar">
        <h2>Available appointment slots</h2>
        <div className="row">
          <select value={service} onChange={(e) => setService(e.target.value)} aria-label="Filter by service">
            <option value="">All services</option>
            {services.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <button className="secondary" onClick={load} disabled={loading}>Refresh</button>
        </div>
      </div>

      {loading && !slots.length ? (
        <p className="muted">Loading available slots…</p>
      ) : !visible.length ? (
        <p className="empty">No available slots right now. Please check back later.</p>
      ) : (
        groupByDay(visible).map((day) => (
          <div key={day[0].starts_at}>
            <h3 className="day">{fmtDay(day[0].starts_at)}</h3>
            <div className="grid">
              {day.map((slot) => (
                <article key={slot.id} className={selected === slot.id ? 'selected' : ''}>
                  <b>{slot.service_name}</b>
                  <p>{fmtTime(slot.starts_at)} – {fmtTime(slot.ends_at)}</p>
                  {selected === slot.id ? (
                    <>
                      <label>
                        Note for the clinic (optional)
                        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={1000} rows={3} />
                      </label>
                      <div className="row">
                        <button onClick={() => book(slot)} disabled={busy}>{busy ? 'Booking…' : 'Confirm booking'}</button>
                        <button className="secondary" onClick={() => select(null)} disabled={busy}>Back</button>
                      </div>
                    </>
                  ) : (
                    <button onClick={() => select(slot)}>Book this slot</button>
                  )}
                </article>
              ))}
            </div>
          </div>
        ))
      )}
    </section>
  )
}
