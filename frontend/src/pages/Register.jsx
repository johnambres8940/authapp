import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api, { errorMessage } from '../api/client.js'
import Alert from '../components/Alert.jsx'
import { LIMITS } from '../limits.js'

export default function Register() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', email: '', password: '', confirm: '' })
  const [alert, setAlert] = useState(null)
  const [busy, setBusy] = useState(false)
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])   // cleanup if the page is left early

  const change = (e) => setForm({ ...form, [e.target.id]: e.target.value })

  // Quick checks in the browser. The server checks everything again.
  function validate() {
    const u = form.username.trim()
    if (u.length < LIMITS.USERNAME_MIN || u.length > LIMITS.USERNAME_MAX || !LIMITS.USERNAME_PATTERN.test(u))
      return `Username must be ${LIMITS.USERNAME_MIN}-${LIMITS.USERNAME_MAX} letters, numbers or underscores.`
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim()) || form.email.length > LIMITS.EMAIL_MAX) return 'Enter a valid email address.'
    if (form.password.length < LIMITS.PASSWORD_MIN) return `Password must be at least ${LIMITS.PASSWORD_MIN} characters.`
    if (form.password.length > LIMITS.PASSWORD_MAX) return `Password must be at most ${LIMITS.PASSWORD_MAX} characters.`
    if (form.password !== form.confirm) return 'Passwords do not match.'
    return null
  }

  async function onSubmit(e) {
    e.preventDefault()
    const problem = validate()
    if (problem) return setAlert({ type: 'danger', text: problem })

    setBusy(true)
    try {
      const { data } = await api.post('/api/auth/register', {
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
        confirm: form.confirm,
      })
      setAlert({ type: 'success', text: data.message })
      timer.current = setTimeout(() => navigate('/login'), 1200)
    } catch (err) {
      setAlert({ type: 'danger', text: errorMessage(err) })
      setBusy(false)
    }
  }

  return (
    <div className="container">
      <div className="card auth-card p-4">
        <h1 className="brand h4 mb-3">Create account</h1>
        <Alert alert={alert} />
        <form onSubmit={onSubmit} noValidate>
          <div className="mb-3">
            <label className="form-label" htmlFor="username">Username</label>
            <input type="text" className="form-control" id="username" value={form.username} onChange={change}
              maxLength={LIMITS.USERNAME_MAX} autoComplete="username" required />
          </div>
          <div className="mb-3">
            <label className="form-label" htmlFor="email">Email</label>
            <input type="email" className="form-control" id="email" value={form.email} onChange={change}
              maxLength={LIMITS.EMAIL_MAX} autoComplete="email" required />
          </div>
          <div className="mb-3">
            <label className="form-label" htmlFor="password">Password</label>
            <input type="password" className="form-control" id="password" value={form.password} onChange={change}
              maxLength={LIMITS.PASSWORD_MAX} autoComplete="new-password" required />
            <div className="form-text">{LIMITS.PASSWORD_MIN}-{LIMITS.PASSWORD_MAX} characters.</div>
          </div>
          <div className="mb-3">
            <label className="form-label" htmlFor="confirm">Confirm password</label>
            <input type="password" className="form-control" id="confirm" value={form.confirm} onChange={change}
              maxLength={LIMITS.PASSWORD_MAX} autoComplete="new-password" required />
          </div>
          <button type="submit" className="btn btn-primary w-100" disabled={busy}>
            {busy ? 'Creating...' : 'Register'}
          </button>
        </form>
        <p className="text-center mt-3 mb-0">Already registered? <Link to="/login">Log in</Link></p>
      </div>
    </div>
  )
}
