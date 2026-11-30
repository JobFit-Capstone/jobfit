import { CalendarDays, ExternalLink, Flag, Globe, Mail, MapPin, NotebookText, Phone, Settings, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'
import Avatar from '../components/Avatar'
import { PageBody } from '../components/PageHeader'
import PersonalInfoForm from '../components/profile/PersonalInfoForm'
import ProfileAnalyses from '../components/profile/ProfileAnalyses'
import ProfileDocuments from '../components/profile/ProfileDocuments'
import ProfileSavedJobs from '../components/profile/ProfileSavedJobs'
import SectionCard from '../components/SectionCard'
import { ProfileFormSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { useAuth } from '../context/AuthContext'
import { useApi } from '../hooks/useApi'
import { getProfile } from '../services/api'

const heroChip = 'inline-flex min-w-0 items-center gap-1.5 rounded-full bg-white/15 px-3.5 py-1.5 text-[13px] font-bold'

export default function ProfilePage() {
  const { session } = useAuth()
  const { data: profile, setData: setProfile, error, retry, loading } = useApi(getProfile)
  // Supabase Auth owns the sign-in email; profiles.email is a copy made at signup.
  const email = session?.user.email ?? profile?.email ?? ''
  const name = profile?.full_name || email.split('@')[0] || 'Your profile'
  const memberSince = profile && new Date(profile.created_at).toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
  const links = [
    { href: profile?.linkedin_url, label: 'LinkedIn', icon: ExternalLink },
    { href: profile?.portfolio_url, label: 'Portfolio', icon: Globe },
  ].filter((link): link is typeof link & { href: string } => Boolean(link.href))

  return (
    <PageBody className="space-y-6">
      <header className="relative flex flex-wrap items-center gap-6 overflow-hidden rounded-[28px] bg-navy p-6 text-white sm:p-8">
        <Avatar name={name} className="size-24 border-[5px] border-white font-display text-[34px] sm:size-28 sm:text-[40px]" />
        <div className="flex min-w-0 flex-[1_1_280px] flex-col gap-2">
          <h1 className="truncate font-display text-4xl font-extrabold tracking-[-0.025em]">{name}</h1>
          {email && <p className="flex min-w-0 items-center gap-1.5 text-base text-on-navy"><Mail size={16} aria-hidden /><span className="truncate">{email}</span></p>}
          <ul className="mt-1 flex flex-wrap gap-2">
            {memberSince && (
              <li className="inline-flex items-center gap-1.5 rounded-full bg-orange px-3.5 py-1.5 text-[13px] font-extrabold text-navy">
                <CalendarDays size={14} aria-hidden />Member since {memberSince}
              </li>
            )}
            {profile?.location && <li className={heroChip}><MapPin size={14} aria-hidden />{profile.location}</li>}
            {profile?.phone && <li className={heroChip}><Phone size={14} aria-hidden />{profile.phone}</li>}
            {links.map(({ href, label, icon: Icon }) => (
              <li key={label}>
                <a href={href} target="_blank" rel="noreferrer" className={`${heroChip} hover:bg-white/25`}>
                  {label} <Icon size={14} aria-hidden />
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div className="flex items-center gap-3.5">
          <span aria-hidden="true" className="hidden size-[58px] -rotate-10 items-center justify-center rounded-2xl bg-sky text-sky-ink md:flex">
            <Flag size={28} />
          </span>
          <span aria-hidden="true" className="hidden size-[58px] rotate-8 items-center justify-center rounded-2xl bg-mint text-mint-ink md:flex">
            <NotebookText size={28} />
          </span>
          <Link to="/settings" className="inline-flex min-h-[46px] items-center gap-2 rounded-full bg-white px-5 text-sm font-bold text-navy hover:bg-gray-100">
            <Settings size={16} aria-hidden /> Account settings
          </Link>
        </div>
      </header>

      <div className="grid items-start gap-5 lg:grid-cols-2">
        <div className="space-y-5">
          {profile ? (
            <PersonalInfoForm key={profile.id} profile={profile} email={email} onSaved={setProfile} />
          ) : (
            <SectionCard id="personal-info" icon={UserRound} title="Personal information">
              {loading && <ProfileFormSkeleton label="Loading your profile…" />}
              {error && <ErrorMessage message={error} onRetry={retry} />}
            </SectionCard>
          )}
          <ProfileAnalyses />
        </div>
        <div className="space-y-5">
          <ProfileDocuments />
          <ProfileSavedJobs />
        </div>
      </div>
    </PageBody>
  )
}
