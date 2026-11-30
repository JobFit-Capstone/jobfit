import { CalendarDays, ExternalLink, Globe, Mail, MapPin, Phone, Settings, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'
import Avatar from '../components/Avatar'
import Page from '../components/PageHeader'
import PersonalInfoForm from '../components/profile/PersonalInfoForm'
import ProfileAnalyses from '../components/profile/ProfileAnalyses'
import ProfileDocuments from '../components/profile/ProfileDocuments'
import ProfileSavedJobs from '../components/profile/ProfileSavedJobs'
import SectionCard from '../components/SectionCard'
import { ProfileFormSkeleton } from '../components/Skeleton'
import { ErrorMessage } from '../components/StatusMessage'
import { button, chip } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useApi } from '../hooks/useApi'
import { getProfile } from '../services/api'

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
    <Page
      eyebrow="Your profile"
      title={name}
      actions={<Link to="/settings" className={button.secondary}><Settings size={16} aria-hidden /> Account settings</Link>}
    >
      <section aria-label="Account summary" className="flex flex-wrap items-center gap-5 rounded-[22px] border border-line bg-white p-6">
        <Avatar name={name} className="size-16 font-display text-2xl" />
        <div className="flex min-w-0 flex-1 flex-col gap-2.5">
          {email && <p className="flex min-w-0 items-center gap-1.5 text-base font-bold"><Mail size={16} aria-hidden /><span className="truncate">{email}</span></p>}
          <ul className="flex flex-wrap gap-2">
            {memberSince && <li className={chip.peach}><CalendarDays size={14} aria-hidden />Member since {memberSince}</li>}
            {profile?.location && <li className={chip.mist}><MapPin size={14} aria-hidden />{profile.location}</li>}
            {profile?.phone && <li className={chip.mist}><Phone size={14} aria-hidden />{profile.phone}</li>}
            {links.map(({ href, label, icon: Icon }) => (
              <li key={label}>
                <a href={href} target="_blank" rel="noreferrer" className={`${chip.mist} hover:bg-indigo-200`}>
                  {label} <Icon size={14} aria-hidden />
                </a>
              </li>
            ))}
          </ul>
        </div>
      </section>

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
    </Page>
  )
}
