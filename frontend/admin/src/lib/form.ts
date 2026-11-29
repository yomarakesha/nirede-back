export function emptyToNull(value: string) {
  return value.trim() || null
}

export function numberOrNull(value: string) {
  return value.trim() === '' ? null : Number(value)
}

export function isoToDateInput(iso: string) {
  const date = new Date(iso)
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

export function dateInputToIso(value: string, endOfDay = false) {
  return new Date(`${value}T${endOfDay ? '23:59:59' : '00:00:00'}`).toISOString()
}
