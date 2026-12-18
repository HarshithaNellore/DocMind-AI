export function formatFileSizeFromMb(sizeMb) {
  if (typeof sizeMb !== 'number' || Number.isNaN(sizeMb)) return '—'
  if (sizeMb < 0.01) {
    const kb = Math.max(1, Math.round(sizeMb * 1024))
    return `${kb} KB`
  }
  return `${sizeMb.toFixed(2)} MB`
}

export function formatUploadDate(isoValue) {
  if (!isoValue) return '—'
  const date = new Date(isoValue)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date)
}

export function formatDateTime(isoValue) {
  if (!isoValue) return '—'
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(isoValue) ? isoValue : `${isoValue}Z`
  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}
