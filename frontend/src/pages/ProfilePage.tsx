import { CalendarDays, ExternalLink, Globe, Mail, MapPin, Phone, UserRound } from 'lucide-react'
import Avatar from '../components/Avatar'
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
    <div className="space-y-6">
      <header className="flex flex-wrap items-center gap-4 rounded-xl border border-gray-200 bg-white p-5">
        <Avatar name={name} className="size-16 text-xl" />
        <div className="min-w-0 flex-1 space-y-1.5">
          <h1 className="truncate text-2xl font-semibold">{name}</h1>
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-gray-600">
            {email && <li className="flex min-w-0 items-center gap-1.5"><Mail size={14} aria-hidden /><span className="truncate">{email}</span></li>}
            {profile?.phone && <li className="flex items-center gap-1.5"><Phone size={14} aria-hidden />{profile.phone}</li>}
            {profile?.location && <li className="flex items-center gap-1.5"><MapPin size={14} aria-hidden />{profile.location}</li>}
            {memberSince && <li className="flex items-center gap-1.5"><CalendarDays size={14} aria-hidden />Member since {memberSince}</li>}
          </ul>
          {links.length > 0 && (
            <div className="flex flex-wrap gap-3 text-sm">
              {links.map(({ href, label, icon: Icon }) => (
                <a key={label} href={href} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">
                  {label} <Icon size={14} aria-hidden />
                </a>
              ))}
            </div>
          )}
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div>
          {profile ? (
            <PersonalInfoForm key={profile.id} profile={profile} email={email} onSaved={setProfile} />
          ) : (
            <SectionCard id="personal-info" icon={UserRound} title="Personal information">
              {loading && <ProfileFormSkeleton label="Loading your profile…" />}
              {error && <ErrorMessage message={error} onRetry={retry} />}
            </SectionCard>
          )}
        </div>
        <div className="space-y-6">
          <ProfileDocuments />
          <ProfileSavedJobs />
          <ProfileAnalyses />
        </div>
      </div>
    </div>
  )
}
