function initialsFor(name: string) {
  return (
    name
      .trim()
      .split(/\s+/)
      .map((part) => part[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() || 'U'
  )
}

interface AvatarProps {
  name: string
  // Sizing classes, e.g. "size-9 text-sm".
  className?: string
}

export default function Avatar({ name, className = 'size-11 text-[15px]' }: AvatarProps) {
  return (
    <span
      aria-hidden="true"
      className={`flex shrink-0 items-center justify-center rounded-full bg-orange font-bold text-navy ${className}`}
    >
      {initialsFor(name)}
    </span>
  )
}
