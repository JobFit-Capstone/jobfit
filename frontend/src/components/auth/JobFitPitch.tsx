import { Check, FileUp, Gauge, GraduationCap, Plus, Search, Sparkles, type LucideIcon } from 'lucide-react'
import { container } from '../PageHeader'
import ScoreRing from '../ScoreRing'
import { eyebrow } from '../ui'

interface Step {
  icon: LucideIcon
  title: string
  text: string
  tile: string
}

const STEPS: Step[] = [
  { icon: FileUp, title: 'Upload your resume', tile: 'bg-mist text-navy -rotate-6',
    text: 'Drop in a PDF. JobFit pulls out your skills, experience, and education.' },
  { icon: Search, title: 'Pick a job', tile: 'bg-peach text-peach-ink rotate-6',
    text: 'Paste any job description, or browse postings ranked by how well they match you.' },
  { icon: Gauge, title: 'See your fit', tile: 'bg-mint text-mint-ink -rotate-3',
    text: 'Get a match score, plus the skills you already have and the ones you are missing.' },
  { icon: Sparkles, title: 'Close the gap', tile: 'bg-sky text-sky-ink rotate-3',
    text: 'Tailor your resume to the job with the AI editor, then apply with confidence.' },
]

const HIGHLIGHTS = ['Match scores for real postings', 'The skills you’re missing', 'An AI resume editor']
const MATCHED = ['React', 'TypeScript', 'Git']
const MISSING = ['Jest', 'CI/CD']

// The pitch beside the sign-in form: pill, headline, and what JobFit does.
export function JobFitIntro() {
  return (
    <div className="flex min-w-0 flex-col gap-6">
      <p className="inline-flex items-center gap-2 self-start rounded-full bg-peach px-3.5 py-2 text-sm font-bold text-peach-ink">
        <GraduationCap size={16} aria-hidden="true" />Built for students and new grads
      </p>
      <h2 className="font-display text-5xl leading-[1.02] font-extrabold tracking-[-0.03em] sm:text-[64px]">
        Know your fit before you hit{' '}
        <span className="shadow-[inset_0_-18px_0_var(--color-orange-soft)]">Apply.</span>
      </h2>
      <p className="max-w-[520px] text-xl leading-normal text-ink-2">
        JobFit compares your resume to real job postings and shows where you stand, so every application you
        send is one you’re ready for.
      </p>
      <ul className="flex flex-wrap gap-2">
        {HIGHLIGHTS.map((item) => (
          <li key={item} className="inline-flex items-center gap-1.5 rounded-full bg-mint px-3 py-1.5 text-[13px] font-bold text-mint-ink">
            <Check size={14} strokeWidth={3} aria-hidden="true" />{item}
          </li>
        ))}
      </ul>
    </div>
  )
}

// How-it-works cards and an example result, below the form.
export function JobFitDetails() {
  return (
    <section aria-labelledby="how-it-works" className={`${container} space-y-8 pt-20 pb-24`}>
      <div className="flex flex-col items-center gap-2.5 text-center">
        <p className={`${eyebrow} text-peach-ink`}>How it works</p>
        <h2 id="how-it-works" className="font-display text-4xl font-extrabold tracking-[-0.025em] sm:text-[44px]">
          Four steps to a better fit
        </h2>
      </div>
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <ol className="grid gap-5 sm:grid-cols-2">
          {STEPS.map(({ icon: Icon, title, text, tile }, index) => (
            <li key={title} className="flex flex-col gap-3.5 rounded-3xl border border-line bg-white p-7">
              <div className="flex items-center justify-between">
                <span aria-hidden="true" className={`flex size-14 items-center justify-center rounded-2xl ${tile}`}><Icon size={28} /></span>
                <span aria-hidden="true" className="font-display text-[40px] font-extrabold text-[#ccd5e2]">0{index + 1}</span>
              </div>
              <h3 className="text-[21px] font-extrabold">
                <span className="sr-only">Step {index + 1}: </span>{title}
              </h3>
              <p className="text-base leading-relaxed text-muted">{text}</p>
            </li>
          ))}
        </ol>

        <figure className="flex flex-col gap-5 rounded-[28px] bg-navy p-7 text-white">
          <figcaption className="flex items-start justify-between gap-3">
            <div>
              <p className="font-display text-xl font-extrabold">Junior Frontend Developer</p>
              <p className="text-sm text-on-navy">Sample analysis</p>
            </div>
            <span className="rounded-full bg-orange px-2.5 py-0.5 text-xs font-extrabold text-navy">Example</span>
          </figcaption>
          <div className="flex items-center gap-4">
            <ScoreRing score={78} size={84} dark label="Sample match score 78 out of 100" />
            <p className="text-sm leading-relaxed text-on-navy">
              A strong match. Add the missing skills you really have, and the AI editor can work them into your bullets.
            </p>
          </div>
          <ul className="flex flex-wrap gap-2" aria-label="Skills in the sample analysis">
            {MATCHED.map((skill) => (
              <li key={skill} className="flex items-center gap-1 rounded-full bg-mint px-3 py-1.5 text-[13px] font-bold text-mint-ink">
                <Check size={14} strokeWidth={3} aria-hidden /> {skill}
                <span className="sr-only">(matched)</span>
              </li>
            ))}
            {MISSING.map((skill) => (
              <li key={skill} className="flex items-center gap-1 rounded-full bg-peach px-3 py-1.5 text-[13px] font-bold text-peach-ink">
                <Plus size={14} strokeWidth={3} aria-hidden /> {skill}
                <span className="sr-only">(missing)</span>
              </li>
            ))}
          </ul>
        </figure>
      </div>
    </section>
  )
}
