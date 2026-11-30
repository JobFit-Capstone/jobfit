import {
  Backpack, Check, Flag, GraduationCap, PenLine, Plus, Sparkles, Target, Trophy, Upload,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import CompanyMark from '../components/CompanyMark'
import { container } from '../components/PageHeader'
import ScoreRing from '../components/ScoreRing'
import { clampScore, scoreBand } from '../components/scoreBand'
import { Bone } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button, eyebrow } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { ApiError, getJobsForYou } from '../services/api'

const sectionEyebrow = `${eyebrow} text-peach-ink`
const featureTitle = 'font-display text-[34px] leading-[1.08] font-extrabold tracking-[-0.025em] sm:text-[40px]'
const featureText = 'text-lg leading-relaxed text-ink-2'

const STEPS = [
  { n: '01', title: 'Upload', icon: Backpack, tile: 'bg-mist text-navy -rotate-6',
    text: 'Add your resume once and keep every version in Documents.' },
  { n: '02', title: 'Match', icon: Target, tile: 'bg-peach text-peach-ink rotate-6',
    text: 'Every listing gets a match score plus the skills you have and the ones you’re missing.' },
  { n: '03', title: 'Polish', icon: Sparkles, tile: 'bg-sky text-sky-ink -rotate-3',
    text: 'The AI resume editor suggests line-by-line rewrites tailored to the job you want.' },
]

const SAMPLE_BREAKDOWN = [
  { label: 'Skill coverage', value: 95 },
  { label: 'Word and phrase overlap', value: 84 },
  { label: 'Meaning similarity', value: 96 },
]

// Decorative cards beside the headline. Hidden from assistive tech.
function HeroIllustration() {
  return (
    <div aria-hidden="true" className="relative hidden min-h-[480px] min-w-0 flex-[1_1_440px] md:block">
      <span className="absolute top-0 right-10 flex size-[72px] rotate-12 items-center justify-center rounded-[20px] bg-orange text-navy">
        <GraduationCap size={36} />
      </span>
      <span className="absolute bottom-[70px] left-0 flex size-[60px] -rotate-12 items-center justify-center rounded-[18px] bg-sky text-sky-ink">
        <PenLine size={30} />
      </span>
      <span className="absolute top-[210px] right-0 flex size-14 rotate-8 items-center justify-center rounded-2xl bg-butter text-butter-ink">
        <Flag size={28} />
      </span>

      <div className="absolute top-10 left-6 flex w-[380px] max-w-[88%] -rotate-2 flex-col gap-4 rounded-3xl border border-line bg-white p-[22px] shadow-[0_24px_48px_rgba(0,36,78,0.12)]">
        <div className="flex items-center gap-3.5">
          <CompanyMark name="Lumen Health" />
          <span className="flex flex-1 flex-col gap-1">
            <span className="text-[17px] font-bold">Data Analyst Intern</span>
            <span className="text-sm text-muted">Example match</span>
          </span>
          <ScoreRing score={92} size={62} />
        </div>
        <div className="flex flex-wrap gap-2">
          {['Python', 'Statistics', 'Data viz'].map((skill) => (
            <span key={skill} className="inline-flex items-center gap-1 rounded-full bg-mint px-3 py-1.5 text-[13px] font-bold text-mint-ink">
              <Check size={14} strokeWidth={3} />{skill}
            </span>
          ))}
          <span className="inline-flex items-center gap-1 rounded-full bg-peach px-3 py-1.5 text-[13px] font-bold text-peach-ink">
            <Plus size={14} strokeWidth={3} />SQL
          </span>
        </div>
      </div>

      <div className="absolute right-5 bottom-2.5 flex w-[310px] max-w-[80%] rotate-3 flex-col gap-2.5 rounded-[22px] bg-navy p-5 text-white shadow-[0_24px_48px_rgba(0,36,78,0.18)]">
        <span className="flex items-center gap-2 text-[13px] font-bold text-orange-light">
          <Sparkles size={16} />AI editor tip
        </span>
        <span className="text-[15px] leading-snug font-medium">
          “Helped with data” → “Built a weekly Excel dashboard tracking pantry inventory.”
        </span>
        <span className="self-start rounded-full bg-orange px-3.5 py-1.5 text-[13px] font-extrabold text-navy">Apply tip</span>
      </div>
    </div>
  )
}

async function loadTopMatches() {
  try {
    return await getJobsForYou()
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) {
      throw new Error('Matching isn’t available for your active resume yet. You can still browse jobs.')
    }
    throw error
  }
}

function TopMatches() {
  const { data, error, loading, retry } = useApi(loadTopMatches)
  const jobs = data?.jobs.slice(0, 3) ?? []
  const resumeQuery = data?.resume ? `?${new URLSearchParams({ resume: data.resume.resume_id })}` : ''

  return (
    <section aria-labelledby="top-title" className={`${container} space-y-6 pt-10 pb-18`}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-2">
          <p className={sectionEyebrow}>Picked for you</p>
          <h2 id="top-title" className={featureTitle}>Your top matches</h2>
        </div>
        <Link to="/jobs" className={`${button.link} text-base`}>See all jobs →</Link>
      </div>

      {loading && (
        <div role="status" className="grid gap-5 md:grid-cols-3">
          <span className="sr-only">Finding your top matches…</span>
          {[0, 1, 2].map((index) => (
            <div key={index} className="space-y-4 rounded-3xl border border-line bg-white p-6">
              <div className="flex justify-between"><Bone className="size-[52px] rounded-[14px]" /><Bone className="h-7 w-28 rounded-full" /></div>
              <Bone className="h-5 w-3/4" />
              <Bone className="h-4 w-1/2" />
            </div>
          ))}
        </div>
      )}
      {error && <ErrorMessage message={error} onRetry={retry} />}
      {data && !data.resume && (
        <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-dashed border-line-strong bg-white p-12 text-center">
          <span aria-hidden="true" className="flex size-16 -rotate-8 items-center justify-center rounded-[18px] bg-peach text-peach-ink">
            <Upload size={30} />
          </span>
          <h3 className="font-display text-[22px] font-extrabold">No matches yet</h3>
          <p className="text-[15px] text-muted">Upload a resume and we’ll score every listing against it.</p>
          <Link to="/upload" className={button.primary}>Upload your resume</Link>
        </div>
      )}
      {data?.resume && jobs.length === 0 && (
        <p className="rounded-3xl border border-line bg-white p-6 text-center text-muted">
          No recommendations yet. <Link to="/jobs" className="font-bold text-navy underline">Search for jobs</Link> instead.
        </p>
      )}
      {jobs.length > 0 && (
        <ul className="grid gap-5 md:grid-cols-3">
          {jobs.map((job) => {
            const score = clampScore(job.overall_score)
            const band = scoreBand(score)
            return (
              <li key={job.job_id}>
                <Link to={`/jobs/${job.job_id}${resumeQuery}`}
                  className="flex h-full flex-col gap-4 rounded-3xl border border-line bg-white p-6 hover:border-line-strong hover:shadow-[0_12px_32px_rgba(0,36,78,0.08)] motion-safe:transition-shadow">
                  <span className="flex items-start justify-between gap-3">
                    <CompanyMark name={job.company} />
                    <span className={`rounded-full px-3 py-1.5 text-[13px] font-bold ${band.badge}`}>{score} · {band.label}</span>
                  </span>
                  <span className="flex flex-col gap-1">
                    <span className="text-[19px] font-bold">{job.title}</span>
                    <span className="text-[15px] text-muted">{job.company || 'Company not listed'}</span>
                  </span>
                </Link>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

export default function HomePage() {
  return (
    <>
      <section aria-labelledby="hero-title" className="border-b border-line bg-white">
        <div className={`${container} flex flex-wrap items-center gap-12 pt-14 pb-16 sm:pt-18 sm:pb-22`}>
          <div className="flex min-w-0 flex-[1_1_460px] flex-col gap-6">
            <p className="inline-flex items-center gap-2 self-start rounded-full bg-peach px-3.5 py-2 text-sm font-bold text-peach-ink">
              <GraduationCap size={16} aria-hidden="true" />Built for students and new grads
            </p>
            <h1 id="hero-title" className="font-display text-5xl leading-[1.02] font-extrabold tracking-[-0.03em] sm:text-[68px]">
              Find the jobs your resume is <span className="shadow-[inset_0_-18px_0_var(--color-orange-soft)]">built for.</span>
            </h1>
            <p className="max-w-[520px] text-xl leading-normal text-ink-2">
              Upload your resume once. JobFit scores it against job listings, shows the skills you’re missing, and helps
              you polish it line by line.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/upload" className={button.primaryLg}>
                <Upload size={20} aria-hidden="true" />Upload your resume
              </Link>
              <Link to="/jobs" className={button.secondaryLg}>Browse jobs</Link>
            </div>
            <p className="text-sm text-muted">Works with PDF resumes up to 5 MiB.</p>
          </div>
          <HeroIllustration />
        </div>
      </section>

      <section aria-labelledby="how-title" className={`${container} flex flex-col gap-8 pt-22 pb-10`}>
        <div className="flex flex-col items-center gap-2.5 text-center">
          <p className={sectionEyebrow}>How it works</p>
          <h2 id="how-title" className="font-display text-4xl font-extrabold tracking-[-0.025em] sm:text-[44px]">Three steps to a better fit</h2>
        </div>
        <ol className="grid gap-5 md:grid-cols-3">
          {STEPS.map(({ n, title, icon: Icon, tile, text }) => (
            <li key={n} className="flex flex-col gap-3.5 rounded-3xl border border-line bg-white p-7">
              <div className="flex items-center justify-between">
                <span aria-hidden="true" className={`flex size-14 items-center justify-center rounded-2xl ${tile}`}><Icon size={28} /></span>
                <span aria-hidden="true" className="font-display text-[40px] font-extrabold text-[#ccd5e2]">{n}</span>
              </div>
              <h3 className="text-[21px] font-extrabold">{title}</h3>
              <p className="text-base leading-relaxed text-muted">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-label="Features" className={`${container} flex flex-col gap-22 py-14`}>
        <div className="flex flex-wrap items-center gap-14">
          <div className="flex min-w-0 flex-[1_1_420px] flex-col gap-4.5">
            <p className={sectionEyebrow}>Match scores</p>
            <h2 className={featureTitle}>Know your fit before you apply</h2>
            <p className={featureText}>
              See how your resume lines up with each listing — the skills it names, the wording it shares, and how close
              the overall meaning is — so you spend your time on the roles you can land.
            </p>
            <Link to="/jobs" className={`${button.link} self-start text-base`}>Explore job listings →</Link>
          </div>
          <figure className="flex min-w-0 flex-[1_1_420px] flex-col gap-4.5 rounded-[28px] border border-line bg-white p-7">
            <figcaption className="flex items-center justify-between gap-3">
              <span className="text-[17px] font-bold">Example match · Data Analyst Intern</span>
              <span className="font-display text-[32px] font-extrabold">92</span>
            </figcaption>
            {SAMPLE_BREAKDOWN.map(({ label, value }) => (
              <div key={label} className="flex flex-col gap-2">
                <p className="flex justify-between text-sm font-bold"><span>{label}</span><span>{value}%</span></p>
                <div className="h-3 rounded-full bg-line"><div className="h-3 rounded-full bg-navy" style={{ width: `${value}%` }} /></div>
              </div>
            ))}
          </figure>
        </div>

        <div className="flex flex-wrap-reverse items-center gap-14">
          <figure className="flex min-w-0 flex-[1_1_420px] flex-col gap-3.5 rounded-[28px] bg-peach p-7">
            <div className="flex flex-col gap-2 rounded-[18px] bg-white p-4.5">
              <p className="text-xs font-extrabold tracking-[0.08em] text-muted uppercase">Before</p>
              <p className="text-base text-ink-2 line-through">Hardworking student looking for new opportunities to grow.</p>
            </div>
            <div className="flex flex-col gap-2 rounded-[18px] border-2 border-orange bg-white p-4.5">
              <p className="text-xs font-extrabold tracking-[0.08em] text-peach-ink uppercase">After</p>
              <p className="text-base font-medium text-navy">
                Data science student who turns messy datasets into clear dashboards, seeking a data analyst internship.
              </p>
            </div>
          </figure>
          <div className="flex min-w-0 flex-[1_1_420px] flex-col gap-4.5">
            <p className={sectionEyebrow}>AI resume editor</p>
            <h2 className={featureTitle}>Polish your resume, line by line</h2>
            <p className={featureText}>
              Pick a target job and get specific rewrites: stronger summaries, impact-focused bullets, and the keywords
              the listing asks for. Review every change before you keep it.
            </p>
            <Link to="/documents" className={`${button.link} self-start text-base`}>Open your documents →</Link>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-14">
          <div className="flex min-w-0 flex-[1_1_420px] flex-col gap-4.5">
            <p className={sectionEyebrow}>Saved jobs &amp; history</p>
            <h2 className={featureTitle}>Keep every application on track</h2>
            <p className={featureText}>
              Save listings for later, revisit past analyses, and watch your score climb with every resume version.
            </p>
            <div className="flex flex-wrap gap-4">
              <Link to="/saved" className={`${button.link} text-base`}>See saved jobs →</Link>
              <Link to="/history" className={`${button.link} text-base`}>View history →</Link>
            </div>
          </div>
          <figure aria-label="Example analysis history" className="flex min-w-0 flex-[1_1_420px] flex-col rounded-[28px] border border-line bg-white px-6 py-3">
            {[
              { title: 'Data Analyst Intern', company: 'Lumen Health', score: 92 },
              { title: 'Product Operations Associate', company: 'Pinecrest Energy', score: 66 },
              { title: 'Junior Software Engineer', company: 'Orbit Studios', score: 41 },
            ].map((row, index) => {
              const band = scoreBand(row.score)
              return (
                <div key={row.title} className={`flex items-center gap-3.5 py-4 ${index < 2 ? 'border-b border-line-soft' : ''}`}>
                  <CompanyMark name={row.company} size="sm" />
                  <span className="flex-1 font-bold">{row.title}</span>
                  <span className={`rounded-full px-3 py-1 text-[13px] font-bold ${band.badge}`}>{row.score} · {band.label}</span>
                </div>
              )
            })}
          </figure>
        </div>
      </section>

      <TopMatches />

      <section aria-labelledby="cta-title" className={`${container} pb-24`}>
        <div className="flex flex-wrap items-center justify-between gap-7 overflow-hidden rounded-[32px] bg-orange p-8 sm:p-14">
          <div className="flex flex-[1_1_420px] flex-col gap-3">
            <h2 id="cta-title" className="font-display text-4xl leading-[1.05] font-extrabold tracking-[-0.025em] text-navy sm:text-[44px]">
              Ready to see where you fit?
            </h2>
            <p className="text-lg font-medium text-navy">Upload your resume and get your first match scores.</p>
          </div>
          <div className="flex items-center gap-4.5">
            <span aria-hidden="true" className="flex size-16 -rotate-10 items-center justify-center rounded-[18px] bg-white text-navy">
              <Trophy size={32} />
            </span>
            <Link to="/upload" className={button.primaryLg}>Upload your resume</Link>
          </div>
        </div>
      </section>
    </>
  )
}
