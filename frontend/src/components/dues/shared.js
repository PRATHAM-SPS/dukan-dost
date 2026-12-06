export const STATUS = {
  clear:    { label: 'Clear',    cls: 'bg-success-bg text-success', icon: 'check_circle' },
  ok:       { label: 'On time',  cls: 'bg-tea-100 text-primary',   icon: 'schedule' },
  overdue:  { label: 'Overdue',  cls: 'bg-gold-100 text-warning',  icon: 'warning' },
  critical: { label: 'Critical', cls: 'bg-error-bg text-error',    icon: 'error' },
}
export const AGE = [
  ['0-6', '0–6 days', '#4CAF7A'],
  ['7-14', '7–14 days', '#E9B949'],
  ['15-29', '15–29 days', '#E08A3C'],
  ['30+', '30+ days', '#C0392B'],
]
export const chipBase = 'inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full font-label-sm text-label-sm whitespace-nowrap'
export const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`
