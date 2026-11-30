// Shared class names for the JobFit look: pill buttons, white rounded cards,
// uppercase eyebrows, and soft status tints.

const pill = 'inline-flex items-center justify-center gap-2 rounded-full font-bold whitespace-nowrap motion-safe:transition-colors disabled:cursor-not-allowed disabled:opacity-60 aria-disabled:pointer-events-none aria-disabled:opacity-60'

export const button = {
  primary: `${pill} min-h-11 bg-navy px-5 text-sm text-white hover:bg-navy-deep`,
  secondary: `${pill} min-h-11 border-[1.5px] border-line-strong bg-white px-5 text-sm text-navy hover:bg-gray-50`,
  // Large hero buttons.
  primaryLg: `${pill} min-h-14 bg-navy px-7 text-[17px] text-white hover:bg-navy-deep`,
  secondaryLg: `${pill} min-h-14 border-2 border-line-strong bg-white px-6 text-[17px] text-navy hover:bg-gray-50`,
  soft: `${pill} min-h-10 bg-mist px-4 text-[13px] text-mist-ink hover:bg-indigo-200`,
  danger: `${pill} min-h-10 border-[1.5px] border-red-200 bg-white px-4 text-[13px] text-red-700 hover:bg-red-50`,
  icon: 'inline-flex size-10 shrink-0 items-center justify-center rounded-full border-[1.5px] border-line bg-white text-ink-2 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60',
  link: 'inline-flex min-h-11 items-center gap-1 font-bold text-navy hover:underline',
}

export const card = 'rounded-3xl border border-line bg-white'
export const eyebrow = 'text-[13px] font-bold uppercase tracking-[0.1em]'
export const sectionTitle = 'font-display text-[22px] font-extrabold tracking-[-0.01em]'

export const field = 'block h-[46px] w-full rounded-xl border-[1.5px] border-line bg-white px-3.5 text-[15px] font-medium text-navy outline-none placeholder:text-gray-400 focus:border-navy focus:ring-2 focus:ring-navy/15 disabled:opacity-60'
export const textarea = 'block w-full rounded-xl border-[1.5px] border-line bg-white px-3.5 py-3 text-[15px] font-medium text-navy outline-none placeholder:text-gray-400 focus:border-navy focus:ring-2 focus:ring-navy/15 disabled:opacity-60'
export const fieldLabel = 'text-[13px] font-bold text-ink-2'

export const chip = {
  neutral: 'inline-flex items-center gap-1.5 rounded-full bg-chip px-2.5 py-0.5 text-xs font-bold text-ink-2',
  mint: 'inline-flex items-center gap-1.5 rounded-full bg-mint px-3 py-1.5 text-[13px] font-bold text-mint-ink',
  peach: 'inline-flex items-center gap-1.5 rounded-full bg-peach px-3 py-1.5 text-[13px] font-bold text-peach-ink',
  mist: 'inline-flex items-center gap-1.5 rounded-full bg-mist px-3 py-1.5 text-[13px] font-bold text-mist-ink',
}

// A toggle chip in a filter row.
export function filterChip(on: boolean) {
  return `inline-flex min-h-10 items-center rounded-full border-[1.5px] px-4 text-sm font-bold motion-safe:transition-colors ${
    on ? 'border-navy bg-navy text-white' : 'border-line bg-white text-ink-2 hover:border-line-strong'}`
}
