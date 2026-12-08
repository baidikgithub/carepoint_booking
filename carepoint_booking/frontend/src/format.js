const dayFmt = new Intl.DateTimeFormat(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' })
const dateTimeFmt = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export const fmtDay = (v) => dayFmt.format(new Date(v))
export const fmtTime = (v) => timeFmt.format(new Date(v))
export const fmtDateTime = (v) => dateTimeFmt.format(new Date(v))

export function fmtRange(start, end) {
  const sameDay = new Date(start).toDateString() === new Date(end).toDateString()
  return `${fmtDateTime(start)} – ${sameDay ? fmtTime(end) : fmtDateTime(end)}`
}

export const isPast = (v) => new Date(v) <= new Date()

// Value for <input type="datetime-local"> in the user's local time zone.
export function toLocalInput(date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 16)
}

export function groupByDay(slots) {
  const days = new Map()
  for (const slot of slots) {
    const key = new Date(slot.starts_at).toDateString()
    if (!days.has(key)) days.set(key, [])
    days.get(key).push(slot)
  }
  return [...days.values()]
}
