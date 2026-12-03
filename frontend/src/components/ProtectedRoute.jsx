import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

// Pages that need a login. No token -> go to /login.
export function ProtectedRoute({ children }) {
  const { isAuthed } = useAuth()
  return isAuthed ? children : <Navigate to="/login" replace />
}

// Pages for visitors only (home, login, register). Already logged in -> go to /profile.
export function PublicOnlyRoute({ children }) {
  const { isAuthed } = useAuth()
  return isAuthed ? <Navigate to="/profile" replace /> : children
}
