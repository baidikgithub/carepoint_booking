import React, { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { fmtDateTime, fmtRange, isPast, toLocalInput } from '../format'
import StatusBadge from './StatusBadge'

const DEFAULT_DURATION_MIN = 30

function SlotForm({ notify, onCreated }) {
  const [services, setServices] = useState([])
  const [service, setService] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api('/services')
      .then(setServices)
      .catch((err) => notify('err', `Could not load services: ${err.message}`))
  }, [notify])

  function changeStart(value) {
    setStart(value)
    // Suggest an end time if none is set yet, or if it is no longer after the start.
    if (value && (!end || new Date(end) <= new Date(value))) {
      setEnd(toLocalInput(new Date(new Date(value).getTime() + DEFAULT_DURATION_MIN * 60000)))
    }
  }

  async function submit(e) {
    e.preventDefault()
    if (new Date(end) <= new Date(start)) {
      notify('err', 'End time must be after start time.')
      return
    }
    setBusy(true)
    try {
      const slot = await api('/admin/slots', {
        method: 'POST',
        body: { service_name: service, starts_at: new Date(start).toISOString(), ends_at: new Date(end).toISOString() },
      })
      notify('ok', `Created slot: ${slot.service_name}, ${fmtRange(slot.starts_at, slot.ends_at)}.`)
      setStart('')
      setEnd('')
      onCreated()
    } catch (err) {
      notify('err', err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <article>
      <h2>Create availability slot</h2>
      <form className="slotform" onSubmit={submit}>
        <label>
          Service
          <select value={service} onChange={(e) => setService(e.target.value)} required disabled={!services.length}>
            <option value="" disabled>{services.length ? 'Select a service…' : 'Loading services…'}</option>
            {services.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </label>
        <label>
          Start
          <input type="datetime-local" value={start} min={toLocalInput(new Date())} onChange={(e) => changeStart(e.target.value)} required />
        </label>
        <label>
          End
          <input type="datetime-local" value={end} min={start || toLocalInput(new Date())} onChange={(e) => setEnd(e.target.value)} required />
        </label>
        <button disabled={busy}>{busy ? 'Creating…' : 'Create slot'}</button>
      </form>
    </article>
  )
}

export default function AdminView({ notify }) {
  const [slots, setSlots] = useState([])
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [showPastSlots, setShowPastSlots] = useState(false)
  const [statusFilter, setStatusFilter] = useState('')
  const [busy, setBusy] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const bookingQuery = statusFilter ? `?status=${statusFilter}` : ''
      const slotQuery = showPastSlots ? '' : '?upcoming_only=true'
      const [s, b] = await Promise.all([api(`/admin/slots${slotQuery}`), api(`/admin/bookings${bookingQuery}`)])
      setSlots(s)
      setBookings(b)
    } catch (err) {
      notify('err', err.message)
    } finally {
      setLoading(false)
    }
  }, [notify, showPastSlots, statusFilter])

  useEffect(() => {
    load()
  }, [load])

  async function run(key, action, success) {
    setBusy(key)
    try {
      await action()
      notify('ok', success)
    } catch (err) {
      notify('err', err.message)
    } finally {
      setBusy(null)
      load()
    }
  }

  const toggleSlot = (s) =>
    s.active
      ? run(`slot-${s.id}`, () => api(`/admin/slots/${s.id}`, { method: 'DELETE' }), `Slot #${s.id} deactivated.`)
      : run(`slot-${s.id}`, () => api(`/admin/slots/${s.id}/activate`, { method: 'PATCH' }), `Slot #${s.id} re-activated.`)

  function cancelBooking(b) {
    if (!window.confirm(`Cancel ${b.customer.name}'s booking on ${fmtDateTime(b.slot.starts_at)}?`)) return
    run(`booking-${b.id}`, () => api(`/bookings/${b.id}/cancel`, { method: 'PATCH' }), `Booking #${b.id} cancelled.`)
  }

  return (
    <section>
      <SlotForm notify={notify} onCreated={load} />

      <div className="toolbar">
        <h2>Manage slots</h2>
        <label className="check">
          <input type="checkbox" checked={showPastSlots} onChange={(e) => setShowPastSlots(e.target.checked)} />
          Show past slots
        </label>
      </div>
      {loading && !slots.length ? (
        <p className="muted">Loading…</p>
      ) : !slots.length ? (
        <p className="empty">No slots yet. Create one above.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>#</th><th>Service</th><th>Time</th><th>Status</th><th /></tr>
            </thead>
            <tbody>
              {slots.map((s) => (
                <tr key={s.id} className={!s.active ? 'dim' : ''}>
                  <td>{s.id}</td>
                  <td>{s.service_name}</td>
                  <td>{fmtRange(s.starts_at, s.ends_at)}</td>
                  <td>
                    {!s.active ? <span className="badge cancelled">Inactive</span>
                      : s.booked ? <span className="badge confirmed">Booked</span>
                      : isPast(s.starts_at) ? <span className="badge done">Expired</span>
                      : <span className="badge open">Open</span>}
                  </td>
                  <td className="actions">
                    {!s.booked && !isPast(s.starts_at) && (
                      <button className={s.active ? 'danger small' : 'small'} disabled={busy === `slot-${s.id}`} onClick={() => toggleSlot(s)}>
                        {s.active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="toolbar">
        <h2>All customer bookings</h2>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter bookings by status">
          <option value="">All statuses</option>
          <option value="confirmed">Confirmed</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>
      {!bookings.length ? (
        <p className="empty">{loading ? 'Loading…' : 'No bookings found.'}</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>#</th><th>Customer</th><th>Service</th><th>Time</th><th>Status</th><th>Notes</th><th /></tr>
            </thead>
            <tbody>
              {bookings.map((b) => (
                <tr key={b.id}>
                  <td>{b.id}</td>
                  <td>{b.customer.name}<br /><small>{b.customer.email}</small></td>
                  <td>{b.slot.service_name}</td>
                  <td>{fmtRange(b.slot.starts_at, b.slot.ends_at)}</td>
                  <td><StatusBadge booking={b} /></td>
                  <td className="notes-cell">{b.notes || <span className="muted">—</span>}</td>
                  <td className="actions">
                    {b.status === 'confirmed' && !isPast(b.slot.starts_at) && (
                      <button className="danger small" disabled={busy === `booking-${b.id}`} onClick={() => cancelBooking(b)}>Cancel</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
