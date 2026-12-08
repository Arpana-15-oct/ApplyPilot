// Every network call lives here. Pages never call fetch directly.
// The backend address comes from .env (VITE_API_URL), default http://localhost:8000.

export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  constructor(message, { status = 0, issues = [] } = {}) {
    super(message)
    this.status = status
    this.issues = issues // truthfulness problems, when the backend sends them
  }
}

// ----- sign-in token -----
const TOKEN_KEY = 'applypilot.token'

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // storage blocked: the person will simply have to sign in again next visit
  }
}

async function send(path, { method = 'GET', json, form } = {}) {
  const headers = {}
  if (json) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let res
  try {
    res = await fetch(`${API_URL}${path}`, { method, headers, body: json ? JSON.stringify(json) : form })
  } catch {
    throw new ApiError(`Cannot reach the server at ${API_URL}. Is the backend running?`)
  }

  if (!res.ok) {
    let detail
    try {
      detail = (await res.json()).detail
    } catch {
      // body was not JSON
    }
    let message = `Something went wrong (${res.status}).`
    if (typeof detail === 'string') message = detail
    else if (Array.isArray(detail)) message = 'Please check the fields you filled in.'
    else if (detail?.message) message = detail.message
    // An expired token: tell the app so it can show the sign-in page.
    if (res.status === 401 && token) window.dispatchEvent(new Event('applypilot:signed-out'))
    throw new ApiError(message, { status: res.status, issues: detail?.issues ?? [] })
  }
  return res
}

const request = async (path, options) => (await send(path, options)).json()

// ----- account -----
export const register = (body) => request('/api/auth/register', { method: 'POST', json: body })
export const login = (body) => request('/api/auth/login', { method: 'POST', json: body })
export const getMe = () => request('/api/auth/me')

// ----- resume and tailoring -----
export function uploadResume(file) {
  const form = new FormData()
  form.append('file', file)
  return request('/api/resumes', { method: 'POST', form })
}

export async function getLatestResume() {
  try {
    return await request('/api/resumes/latest')
  } catch (err) {
    if (err.status === 404) return null // no resume uploaded yet
    throw err
  }
}

export const createTailoring = (body) => request('/api/tailor', { method: 'POST', json: body })
export const getTailoring = (id) => request(`/api/tailor/${id}`)
export const decideSuggestion = (id, body) => request(`/api/tailor/${id}/decisions`, { method: 'PUT', json: body })
export const exportResume = (id) => request(`/api/tailor/${id}/export`)
export const markApplied = (id) => request(`/api/tailor/${id}/apply`, { method: 'POST' })

// The PDF needs the sign-in header, so it is fetched here and handed back as a file.
export async function downloadPdf(id) {
  const res = await send(`/api/tailor/${id}/export.pdf`)
  const filename = res.headers.get('X-Filename') ?? 'resume.pdf'
  return { filename, blob: await res.blob() }
}

// ----- tracker -----
export const getTracker = () => request('/api/applications')
export const addApplication = (body) => request('/api/applications', { method: 'POST', json: body })
export const updateApplication = (id, status) =>
  request(`/api/applications/${id}`, { method: 'PATCH', json: { status } })

// ----- apply assist -----
export const getAutofill = (id) => request(`/api/autofill/${id}`)
export const getProfile = () => request('/api/profile')
export const saveProfile = (body) => request('/api/profile', { method: 'PUT', json: body })

// ----- job discovery -----
export const getPreferences = () => request('/api/preferences')
export const savePreferences = (body) => request('/api/preferences', { method: 'PUT', json: body })
export const refreshJobs = () => request('/api/jobs/refresh', { method: 'POST' })
export const listJobs = ({ q = '', type = 'any', source = '' } = {}) => {
  const params = new URLSearchParams({ q, type, source })
  return request(`/api/jobs?${params}`)
}
export const tailorForJob = (id) => request(`/api/jobs/${id}/tailor`, { method: 'POST' })
