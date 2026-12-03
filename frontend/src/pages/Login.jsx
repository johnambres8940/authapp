import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api, { errorMessage } from '../api/client.js'
import Alert from '../components/Alert.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function Login() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [identity, setIdentity] = useState('')
  const [password, setPassword] = useState('')
  const [alert, setAlert] = useState(null)
  const [busy, setBusy] = useState(false)

  async function onSubmit(e) {
    e.preventDefault()
    if (!identity.trim() || !password) return setAlert({ type: 'danger', text: 'Enter your username/email and password.' })

    setBusy(true)
    try {
      const { data } = await api.post('/api/auth/login', { identity: identity.trim(), password })
      login(data.token, data.username)          // saves the token, the route guard then opens /profile
      navigate('/profile', { replace: true })
    } catch (err) {
      setAlert({ type: 'danger', text: errorMessage(err) })
      setBusy(false)
    }
  }

  return (
    <div className="container">
      <div className="card auth-card p-4">
        <h1 className="brand h4 mb-3">Welcome back</h1>
        <Alert alert={alert} />
        <form onSubmit={onSubmit} noValidate>
          <div className="mb-3">
            <label className="form-label" htmlFor="identity">Username or email</label>
            <input type="text" className="form-control" id="identity" value={identity}
              onChange={(e) => setIdentity(e.target.value)} autoComplete="username" required />
          </div>
          <div className="mb-3">
            <label className="form-label" htmlFor="password">Password</label>
            <input type="password" className="form-control" id="password" value={password}
              onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </div>
          <button type="submit" className="btn btn-primary w-100" disabled={busy}>
            {busy ? 'Signing in...' : 'Log in'}
          </button>
        </form>
        <p className="text-center mt-3 mb-0">New here? <Link to="/register">Create an account</Link></p>
      </div>
    </div>
  )
}
