import { useId, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Button, Card, Icon } from '../components/ui'
import { useAuth } from '../lib/authContext'

const inputClass =
  'w-full rounded-[10px] border border-line-strong bg-white px-3 py-2.5 text-[15px] text-ink placeholder:text-muted'

export default function Login() {
  const { user, signIn, signUp } = useAuth()
  const navigate = useNavigate()
  const nameId = useId()
  const emailId = useId()
  const passId = useId()

  const [mode, setMode] = useState('signin') // signin | signup
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to="/" replace />

  const signingUp = mode === 'signup'

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (signingUp) await signUp(email, password, name)
      else await signIn(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-6 py-12">
      <div className="flex w-full max-w-[420px] flex-col gap-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-[34px] w-[34px] items-center justify-center rounded-lg bg-brand text-white">
            <Icon name="send" size={20} />
          </div>
          <span className="font-display text-2xl font-semibold tracking-tight">ApplyPilot</span>
        </div>

        <Card as="form" onSubmit={onSubmit} className="flex flex-col gap-4">
          <h1 className="m-0 font-display text-2xl font-semibold">
            {signingUp ? 'Create your account' : 'Welcome back'}
          </h1>
          <p className="m-0 text-sm text-ink-2">
            Find jobs and internships, tailor your resume truthfully, and keep track of every application.
          </p>

          {signingUp ? (
            <div className="flex flex-col gap-1.5">
              <label htmlFor={nameId} className="text-sm font-semibold">
                Your name <span className="font-normal text-muted">(optional)</span>
              </label>
              <input id={nameId} autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} className={inputClass} />
            </div>
          ) : null}

          <div className="flex flex-col gap-1.5">
            <label htmlFor={emailId} className="text-sm font-semibold">Email</label>
            <input
              id={emailId}
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={inputClass}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label htmlFor={passId} className="text-sm font-semibold">Password</label>
            <input
              id={passId}
              type="password"
              required
              minLength={signingUp ? 8 : undefined}
              autoComplete={signingUp ? 'new-password' : 'current-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={inputClass}
            />
            {signingUp ? <span className="text-[13px] text-muted">At least 8 characters.</span> : null}
          </div>

          {error ? (
            <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">{error}</p>
          ) : null}

          <Button variant="primary" type="submit" disabled={busy} className="min-h-12 text-[15px] disabled:opacity-50">
            {busy ? 'Please wait…' : signingUp ? 'Create account' : 'Sign in'}
          </Button>
          <button
            type="button"
            onClick={() => {
              setMode(signingUp ? 'signin' : 'signup')
              setError('')
            }}
            className="cursor-pointer border-0 bg-transparent p-0 text-sm font-semibold text-brand-ink underline"
          >
            {signingUp ? 'I already have an account' : 'New here? Create an account'}
          </button>
        </Card>
        <p className="m-0 text-[13px] leading-snug text-muted">
          Nothing is ever sent to an employer without you pressing Submit yourself.
        </p>
      </div>
    </div>
  )
}
