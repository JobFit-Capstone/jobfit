import { Check, FileUp, Gauge, Search, Sparkles, X, type LucideIcon } from 'lucide-react'
import ScoreMeter from '../ScoreMeter'

interface Step {
  icon: LucideIcon
  title: string
  text: string
}

const STEPS: Step[] = [
  { icon: FileUp, title: 'Upload your resume', text: 'Drop in a PDF. JobFit pulls out your skills, experience, and education.' },
  { icon: Search, title: 'Pick a job', text: 'Paste any job description, or browse postings ranked by how well they match you.' },
  { icon: Gauge, title: 'See your fit', text: 'Get a match score, plus the skills you already have and the ones you are missing.' },
  { icon: Sparkles, title: 'Close the gap', text: 'Tailor your resume to the job with the AI editor, then apply with confidence.' },
]

const MATCHED = ['React', 'TypeScript', 'Git']
const MISSING = ['Jest', 'CI/CD']

// Logo, headline, and one-line pitch. `dark` is for the desktop side panel.
export function JobFitIntro({ dark = false }: { dark?: boolean }) {
  return (
    <div>
      <p className={`text-2xl font-bold tracking-tight ${dark ? 'text-white' : 'text-gray-900'}`}>JobFit</p>
      <h2 className={`mt-6 text-3xl font-semibold leading-tight sm:text-4xl ${dark ? 'text-white' : 'text-gray-900'}`}>
        Know your fit before you hit Apply.
      </h2>
      <p className={`mt-3 text-base ${dark ? 'text-gray-300' : 'text-gray-600'}`}>
        JobFit compares your resume to real job postings and shows where you stand, so every application you
        send is one you're ready for.
      </p>
    </div>
  )
}

// How-it-works steps and an example result. Always shown on a dark background.
export function JobFitDetails() {
  return (
    <div className="space-y-8">
      <section aria-labelledby="how-it-works">
        <h3 id="how-it-works" className="text-sm font-semibold uppercase tracking-wider text-gray-400">
          How it works
        </h3>
        <ol className="mt-4 space-y-4">
          {STEPS.map(({ icon: Icon, title, text }, index) => (
            <li key={title} className="flex gap-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-white/10 text-white">
                <Icon size={20} aria-hidden />
              </span>
              <div>
                <p className="font-medium text-white">
                  <span className="sr-only">Step {index + 1}: </span>
                  {title}
                </p>
                <p className="text-sm text-gray-300">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <figure className="rounded-xl bg-white p-5 text-gray-900 shadow-lg">
        <figcaption className="mb-3 flex items-center justify-between gap-3">
          <div>
            <p className="font-semibold">Junior Frontend Developer</p>
            <p className="text-sm text-gray-500">Sample analysis</p>
          </div>
          <span className="rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600">Example</span>
        </figcaption>
        <ScoreMeter label="Overall match" score={78} />
        <ul className="mt-4 flex flex-wrap gap-2" aria-label="Skills in the sample analysis">
          {MATCHED.map((skill) => (
            <li key={skill} className="flex items-center gap-1 rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-medium text-green-800">
              <Check size={12} aria-hidden /> {skill}
              <span className="sr-only">(matched)</span>
            </li>
          ))}
          {MISSING.map((skill) => (
            <li key={skill} className="flex items-center gap-1 rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-800">
              <X size={12} aria-hidden /> {skill}
              <span className="sr-only">(missing)</span>
            </li>
          ))}
        </ul>
      </figure>
    </div>
  )
}
