import axios from 'axios'

export const TOKEN_KEY = 'auth_token'
export const USER_KEY = 'auth_user'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',   // '' = same address (Vite proxy in development)
  timeout: 15000,
})

// Attach the login token to every request:  Authorization: Bearer <token>
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// If the server says 401 (session expired), AuthContext registers a function that logs the user out.
let onUnauthorized = null
export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || ''
    const isCredentialCheck = url.includes('/auth/login') || url.includes('/auth/register')
    if (error.response?.status === 401 && !isCredentialCheck && onUnauthorized) onUnauthorized()
    return Promise.reject(error)
  }
)

// Turn any error into a message for the user.
export function errorMessage(error) {
  if (error.response?.data?.message) return error.response.data.message
  if (error.code === 'ERR_NETWORK' || error.code === 'ECONNABORTED') return 'Cannot reach the server. Is the backend running?'
  return 'Something went wrong.'
}

export default api
