import React, { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { fmtDateTime, fmtRange, isPast } from '../format'
import StatusBadge from './StatusBadge'

const FILTERS = [
  ['upcoming', 'Upcoming'],
  ['past', 'Past'],
  ['cancelled', 'Cancelled'],
  ['all', 'All'],
]

function matches(filter, b) {
  const past = isPast(b.slot.starts_at)
  if (filter === 'upcoming') return b.status === 'confirmed' && !past
  if (filter === 'past') return b.status === 'confirmed' && past
  if (filter === 'cancelled') return b.status === 'cancelled'
  return true
}

export default function BookingsView({ notify }) {
  const [bookings, setBookings] = useState([])
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('upcoming')
  const [moving, setMoving] = useState(null) // booking id being rescheduled
  const [target, setTarget] = useState('')
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [mine, available] = await Promise.all([api('/bookings/mine'), api('/slots')])
      setBookings(mine)
      setSlots(available)
    } catch (err) {
      notify('err', err.message)
    } finally {
      setLoading(false)
    }
  }, [notify])

  useEffect(() => {
    load()
  }, [load])

  async function run(bookingId, action, success) {
    setBusyId(bookingId)
    try {
      await action()
      notify('ok', success)
      setMoving(null)
      setTarget('')
    } catch (err) {
      notify('err', err.message)
    } finally {
      setBusyId(null)
      load()
    }
  }

  function cancel(b) {
    if (!window.confirm(`Cancel your ${b.slot.service_name} appointment on ${fmtDateTime(b.slot.starts_at)}?`)) return
    run(b.id, () => api(`/bookings/${b.id}/cancel`, { method: 'PATCH' }), 'Your booking has been cancelled.')
  }

  function reschedule(b) {
    const slot = slots.find((s) => s.id === Number(target))
    if (!slot) return
    run(
      b.id,
      () => api(`/bookings/${b.id}/reschedule`, { method: 'PATCH', body: { slot_id: slot.id } }),
      `Rescheduled to ${slot.service_name} on ${fmtDateTime(slot.starts_at)}.`,
    )
  }

  // Same service first, then everything else in time order.
  const optionsFor = (b) =>
    [...slots].sort((x, y) =>
      (y.service_name === b.slot.service_name) - (x.service_name === b.slot.service_name) ||
      new Date(x.starts_at) - new Date(y.starts_at))

  let visible = bookings.filter((b) => matches(filter, b))
  if (filter === 'upcoming') visible = [...visible].reverse() // soonest first

  return (
    <section>
      <div className="toolbar">
        <h2>Your appointments</h2>
        <div className="tabs" role="tablist">
          {FILTERS.map(([key, label]) => (
            <button key={key} role="tab" aria-selected={filter === key} className={filter === key ? 'active' : ''} onClick={() => setFilter(key)}>
              {label} ({bookings.filter((b) => matches(key, b)).length})
            </button>
          ))}
        </div>
      </div>

      {loading && !bookings.length ? (
        <p className="muted">Loading your bookings…</p>
      ) : !visible.length ? (
        <p className="empty">No {filter === 'all' ? '' : filter} bookings.</p>
      ) : (
        visible.map((b) => {
          const changeable = b.status === 'confirmed' && !isPast(b.slot.starts_at)
          const busy = busyId === b.id
          return (
            <article key={b.id}>
              <div className="row spread">
                <b>{b.slot.service_name}</b>
                <StatusBadge booking={b} />
              </div>
              <p>{fmtRange(b.slot.starts_at, b.slot.ends_at)}</p>
              {b.notes && <p className="note">“{b.notes}”</p>}
              <small>
                Booking #{b.id} · booked {fmtDateTime(b.created_at)}
                {b.cancelled_at && ` · cancelled ${fmtDateTime(b.cancelled_at)}`}
              </small>

              {changeable && moving === b.id && (
                <div className="row reschedule">
                  {slots.length ? (
                    <select value={target} onChange={(e) => setTarget(e.target.value)} aria-label="New time">
                      <option value="">Choose a new time…</option>
                      {optionsFor(b).map((s) => (
                        <option key={s.id} value={s.id}>{s.service_name} — {fmtRange(s.starts_at, s.ends_at)}</option>
                      ))}
                    </select>
                  ) : (
                    <span className="muted">No other slots are available right now.</span>
                  )}
                  <button onClick={() => reschedule(b)} disabled={!target || busy}>{busy ? 'Saving…' : 'Confirm'}</button>
                  <button className="secondary" onClick={() => { setMoving(null); setTarget('') }} disabled={busy}>Back</button>
                </div>
              )}

              {changeable && moving !== b.id && (
                <div className="row">
                  <button onClick={() => { setMoving(b.id); setTarget('') }} disabled={busy}>Reschedule</button>
                  <button className="danger" onClick={() => cancel(b)} disabled={busy}>Cancel booking</button>
                </div>
              )}
            </article>
          )
        })
      )}
    </section>
  )
}
