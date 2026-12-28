export function formatINR(val: number | null | undefined, decimals = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  return `₹${Number(val).toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}`
}

export function formatMarketCap(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  const cr = val / 1e7
  if (cr >= 100000) return `₹${(cr / 100000).toFixed(2)}L Cr`
  if (cr >= 1000) return `₹${(cr / 1000).toFixed(1)}K Cr`
  return `₹${cr.toFixed(0)} Cr`
}

export function formatVolume(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  if (val >= 1e7) return `${(val / 1e7).toFixed(2)} Cr`
  if (val >= 1e5) return `${(val / 1e5).toFixed(2)} L`
  if (val >= 1e3) return `${(val / 1e3).toFixed(1)} K`
  return `${Math.round(val)}`
}

export function formatPct(val: number | null | undefined, decimals = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return 'N/A'
  const sign = val > 0 ? '+' : ''
  return `${sign}${val.toFixed(decimals)}%`
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return ''
  const diff = (Date.now() - new Date(iso).getTime()) / 1000
  if (diff < 60) return 'just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}
