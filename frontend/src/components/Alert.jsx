// Shows a message box. `alert` looks like { type: 'danger' | 'success', text: '...' } or null.
export default function Alert({ alert }) {
  if (!alert) return null
  return (
    <div className={`alert alert-${alert.type}`} role="alert">
      {alert.text}
    </div>
  )
}
