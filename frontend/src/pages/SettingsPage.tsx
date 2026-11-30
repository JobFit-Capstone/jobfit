import ChangePasswordForm from '../components/settings/ChangePasswordForm'
import Page from '../components/PageHeader'

export default function SettingsPage() {
  return (
    <Page eyebrow="Your account" title="Settings">
      <div className="max-w-2xl space-y-6">
        <ChangePasswordForm />
      </div>
    </Page>
  )
}
