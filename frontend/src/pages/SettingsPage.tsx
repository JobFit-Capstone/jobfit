import { Settings } from 'lucide-react'
import ChangePasswordForm from '../components/settings/ChangePasswordForm'

export default function SettingsPage() {
  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="flex items-center gap-2 text-2xl font-semibold"><Settings aria-hidden /> Settings</h1>
      <ChangePasswordForm />
    </div>
  )
}
