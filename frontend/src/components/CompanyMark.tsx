// A tinted tile with a company's initials, standing in for a logo.

const TINTS = [
  'bg-mint text-mint-ink',
  'bg-mist text-mist-ink',
  'bg-sky text-sky-ink',
  'bg-peach text-peach-ink',
  'bg-butter text-butter-ink',
]

const SIZES = {
  sm: 'size-11 rounded-xl text-sm',
  md: 'size-[52px] rounded-[14px] text-base',
  lg: 'size-[60px] -rotate-3 rounded-2xl text-lg',
}

function initialsOf(name: string) {
  const words = name.split(/[^\p{L}\p{N}]+/u).filter(Boolean)
  if (words.length === 0) return '?'
  const letters = words.length > 1 ? words[0][0] + words[1][0] : words[0].slice(0, 2)
  return letters.toUpperCase()
}

function tintOf(name: string) {
  let hash = 0
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) >>> 0
  return TINTS[hash % TINTS.length]
}

export default function CompanyMark({ name, size = 'md' }: { name: string | null | undefined; size?: keyof typeof SIZES }) {
  const label = name?.trim() || '?'
  return (
    <span aria-hidden="true"
      className={`flex shrink-0 items-center justify-center font-extrabold ${SIZES[size]} ${tintOf(label)}`}>
      {initialsOf(label)}
    </span>
  )
}
