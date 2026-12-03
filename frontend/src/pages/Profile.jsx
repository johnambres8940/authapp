import { useEffect, useState } from 'react'
import api, { errorMessage } from '../api/client.js'
import Alert from '../components/Alert.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { LIMITS } from '../limits.js'

const EMPTY = { name: '', age: '', dob: '', contact: '', bio: '', interests: '' }

export default function Profile() {
  const { logout } = useAuth()
  const [user, setUser] = useState(null)
  const [saved, setSaved] = useState(null)        // profile as stored on the server (for the header and badges)
  const [form, setForm] = useState(EMPTY)
  const [alert, setAlert] = useState(null)
  const [busy, setBusy] = useState(false)

  // Fill the screen from the server's answer.
  function show(res) {
    const p = res.profile
    setUser(res.user)
    setSaved(p)
    setForm({
      name: p.name || '',
      age: p.age ?? '',
      dob: p.dob || '',
      contact: p.contact || '',
      bio: p.bio || '',
      interests: (p.interests || []).join(', '),
    })
  }

  async function load() {
    try {
      const { data } = await api.get('/api/profile')
      show(data)
    } catch (err) {
      if (err.response?.status !== 401) setAlert({ type: 'danger', text: 'Could not load profile.' })   // 401 -> auto logout
    }
  }

  useEffect(() => {
    load()
  }, [])

  const change = (e) => setForm({ ...form, [e.target.id]: e.target.value })

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    try {
      const { data } = await api.put('/api/profile', {
        name: form.name.trim(),
        age: form.age === '' ? null : Number(form.age),
        dob: form.dob,
        contact: form.contact.trim(),
        bio: form.bio.trim(),
        interests: form.interests.split(',').map((s) => s.trim()).filter(Boolean),   // "a, b" -> ["a","b"]
      })
      setAlert({ type: 'success', text: data.message })
      await load()
    } catch (err) {
      if (err.response?.status !== 401) setAlert({ type: 'danger', text: errorMessage(err) })
    } finally {
      setBusy(false)
    }
  }

  async function onLogout() {
    try {
      await api.post('/api/auth/logout')        // server deletes the session from Redis
    } catch {
      /* even if this fails, we still leave */
    }
    logout()                                    // browser forgets the token -> route guard opens /login
  }

  const displayName = saved?.name || user?.username || 'Loading...'

  return (
    <div className="container">
      <div className="card profile-card p-4">
        <div className="d-flex flex-wrap align-items-center justify-content-between gap-3 mb-3">
          <div className="d-flex align-items-center gap-3">
            <div className="avatar">{(saved?.name || user?.username || '?').charAt(0).toUpperCase()}</div>
            <div>
              <h1 className="h4 mb-0">{displayName}</h1>
              <small className="text-muted">{user?.email}</small>
            </div>
          </div>
          <button className="btn btn-outline-danger btn-sm" onClick={onLogout}>Logout</button>
        </div>

        <div className="mb-3">
          {(saved?.interests || []).map((i) => (
            <span key={i} className="badge badge-interest me-1">{i}</span>   // React escapes text, so this is XSS-safe
          ))}
        </div>

        <Alert alert={alert} />

        <form onSubmit={onSubmit} noValidate>
          <div className="row g-3">
            <div className="col-md-6">
              <label className="form-label" htmlFor="name">Full name</label>
              <input type="text" className="form-control" id="name" value={form.name} onChange={change} maxLength={LIMITS.NAME_MAX} />
            </div>
            <div className="col-md-3">
              <label className="form-label" htmlFor="age">Age</label>
              <input type="number" className="form-control" id="age" value={form.age} onChange={change}
                min={LIMITS.AGE_MIN} max={LIMITS.AGE_MAX} />
            </div>
            <div className="col-md-3">
              <label className="form-label" htmlFor="dob">Date of birth</label>
              <input type="date" className="form-control" id="dob" value={form.dob} onChange={change} />
            </div>
            <div className="col-md-6">
              <label className="form-label" htmlFor="contact">Contact number</label>
              <input type="tel" className="form-control" id="contact" value={form.contact} onChange={change}
                maxLength={LIMITS.CONTACT_MAX} />
            </div>
            <div className="col-md-6">
              <label className="form-label" htmlFor="interests">
                Interests <small className="text-muted">(comma separated, max {LIMITS.INTERESTS_MAX_COUNT})</small>
              </label>
              <input type="text" className="form-control" id="interests" value={form.interests} onChange={change}
                placeholder="coding, music, travel" />
            </div>
            <div className="col-12">
              <label className="form-label" htmlFor="bio">Bio</label>
              <textarea className="form-control" id="bio" rows="3" value={form.bio} onChange={change} maxLength={LIMITS.BIO_MAX} />
              <div className="form-text">{form.bio.length}/{LIMITS.BIO_MAX}</div>
            </div>
          </div>
          <button type="submit" className="btn btn-primary mt-3" disabled={busy}>
            {busy ? 'Saving...' : 'Save profile'}
          </button>
        </form>
      </div>
    </div>
  )
}
