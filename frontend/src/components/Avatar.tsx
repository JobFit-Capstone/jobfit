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

export default function Avatar({ name, className = 'size-9 text-sm' }: AvatarProps) {
  return (
    <span
      aria-hidden="true"
      className={`flex shrink-0 items-center justify-center rounded-full bg-indigo-600 font-semibold text-white ${className}`}
    >
      {initialsFor(name)}
    </span>
  )
}
