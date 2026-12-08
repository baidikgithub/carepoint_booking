import React from 'react'
import { isPast } from '../format'

export default function StatusBadge({ booking }) {
  if (booking.status === 'cancelled') return <span className="badge cancelled">Cancelled</span>
  if (isPast(booking.slot.starts_at)) return <span className="badge done">Completed</span>
  return <span className="badge confirmed">Confirmed</span>
}
