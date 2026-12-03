import { Link } from 'react-router-dom'

export default function Home() {
  return (
    <div className="container">
      <div className="card auth-card text-center p-4">
        <h1 className="brand h3 mb-2">Auth System</h1>
        <p className="text-muted">Register, log in and manage your profile.</p>
        <div className="d-grid gap-2">
          <Link to="/login" className="btn btn-primary">Login</Link>
          <Link to="/register" className="btn btn-outline-primary">Create an account</Link>
        </div>
      </div>
    </div>
  )
}
