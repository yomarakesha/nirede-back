import { Navigate, Outlet } from 'react-router'
import { useAuthStore } from '../../../stores/auth'

export function RequireAuth() {
  const isSignedIn = useAuthStore((state) => state.accessToken !== null)

  if (!isSignedIn) return <Navigate to="/login" replace />
  return <Outlet />
}
