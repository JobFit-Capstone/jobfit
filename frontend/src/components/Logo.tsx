import { GraduationCap } from 'lucide-react'

// The tilted tile with a mortarboard. `inverse` is for the navy footer.
export function LogoMark({ inverse = false, className = 'size-10 rounded-xl' }: { inverse?: boolean; className?: string }) {
  return (
    <span aria-hidden="true"
      className={`flex shrink-0 -rotate-6 items-center justify-center ${inverse ? 'bg-orange text-navy' : 'bg-navy text-orange'} ${className}`}>
      <GraduationCap size={22} strokeWidth={2.2} />
    </span>
  )
}

export default function Logo({ inverse = false }: { inverse?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark inverse={inverse} />
      <span className="font-display text-2xl font-extrabold tracking-[-0.02em]">JobFit</span>
    </span>
  )
}
