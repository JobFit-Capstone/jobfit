import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

// Login and signup: signed-in users go straight to the app.
export default function PublicOnlyRoute() {
  const { session, loading } = useAuth()

  if (loading) return null
  if (session) return <Navigate to="/upload" replace />

  return <Outlet />
}
