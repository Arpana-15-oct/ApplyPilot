import { useCallback, useEffect, useId, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Button, Card, CardTitle, Icon, PageTitle } from '../components/ui'
import { getAutofill, getProfile, saveProfile } from '../lib/api'
import { useAsync } from '../lib/useAsync'

const inputClass =
  'w-full rounded-[10px] border border-line-strong bg-white px-3 py-2.5 text-[15px] text-ink placeholder:text-muted'

function FieldRow({ f }) {
  if (f.state === 'filled') {
    return (
      <div className="flex items-center justify-between gap-3 border-b border-line py-2.5">
        <div className="flex min-w-0 flex-col gap-0.5">
          <span className="text-xs text-muted">{f.label}</span>
          <span className="text-sm font-medium break-words">{f.value}</span>
        </div>
        <span className="text-ok">
          <Icon name="check" size={18} label="Filled" />
        </span>
      </div>
    )
  }
  return (
    <div className="my-1.5 flex flex-col gap-2 rounded-lg border border-warn-line bg-[#fffbf2] p-3">
      <span className="text-xs font-semibold text-warn-ink">{f.label}</span>
      <span className="text-sm font-medium">{f.value}</span>
      {f.draft ? (
        <p className="m-0 rounded-lg bg-white p-2.5 text-sm leading-relaxed text-ink-2">{f.draft}</p>
      ) : null}
    </div>
  )
}

const PROFILE_FIELDS = [
  ['full_name', 'Full name'],
  ['email', 'Email'],
  ['phone', 'Phone'],
  ['notice_period', 'Notice period'],
  ['expected_ctc', 'Expected CTC'],
]

function ProfileForm({ onSaved }) {
  const prefix = useId()
  const [values, setValues] = useState(null)
  const [status, setStatus] = useState('')

  useEffect(() => {
    getProfile()
      .then((p) => setValues(Object.fromEntries(PROFILE_FIELDS.map(([k]) => [k, p[k] ?? '']))))
      .catch((err) => setStatus(err.message))
  }, [])

  async function submit(e) {
    e.preventDefault()
    setStatus('')
    try {
      await saveProfile(values)
      setStatus('Saved.')
      await onSaved()
    } catch (err) {
      setStatus(err.message)
    }
  }

  if (!values) return <p className="m-0 text-sm text-ink-2">{status || 'Loading…'}</p>

  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      {PROFILE_FIELDS.map(([key, label]) => (
        <div key={key} className="flex flex-col gap-1.5">
          <label htmlFor={`${prefix}-${key}`} className="text-sm font-semibold">
            {label}
          </label>
          <input
            id={`${prefix}-${key}`}
            value={values[key]}
            onChange={(e) => setValues((v) => ({ ...v, [key]: e.target.value }))}
            className={inputClass}
          />
        </div>
      ))}
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="primary" type="submit">
          Save details
        </Button>
        {status ? (
          <span role="status" className="text-[13px] text-ink-2">
            {status}
          </span>
        ) : null}
      </div>
      <p className="m-0 text-[13px] leading-snug text-muted">
        Stored only on your own server. Leave Expected CTC empty and we will never fill it.
      </p>
    </form>
  )
}

export default function Assist() {
  const { id } = useParams()
  const load = useCallback(() => getAutofill(id), [id])
  const { loading, error, data, reload } = useAsync(load)

  if (loading) return <p className="text-ink-2">Loading the application preview…</p>
  if (error) return <p role="alert" className="text-bad-ink">{error.message}</p>

  const { job, fields } = data
  const needs = fields.filter((f) => f.state === 'needs').length

  return (
    <>
      <PageTitle sub="This is what the Chrome extension fills on the job site. You stay in control and always press Submit yourself.">
        Apply assist
      </PageTitle>

      <div className="flex flex-wrap items-start gap-8">
        <div className="flex w-[420px] max-w-full flex-col overflow-hidden rounded-xl border border-line bg-white shadow-sm">
          <div className="flex items-center gap-2.5 border-b border-line px-5 py-4">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand text-white">
              <Icon name="send" size={16} />
            </div>
            <span className="font-display text-lg font-semibold tracking-tight">ApplyPilot</span>
          </div>

          <div className="flex flex-col gap-1.5 px-5 pt-4 pb-3">
            <span className="text-xs font-semibold tracking-wider text-muted uppercase">Detected application</span>
            <span className="text-[17px] font-semibold">{job.title}</span>
            <span className="text-sm text-ink-2">
              {job.company} on {job.source}
            </span>
          </div>

          <div className="mx-5 rounded-lg bg-warn-tint px-3 py-2.5 text-[13px] leading-snug font-semibold text-warn-ink">
            {fields.length - needs} of {fields.length} fields filled. {needs} need your answer before you submit.
          </div>

          <div className="px-5 pt-3">
            {fields.map((f) => (
              <FieldRow key={f.label} f={f} />
            ))}
          </div>

          <div className="mt-3 flex flex-col gap-2.5 border-t border-line px-5 pt-3.5 pb-5">
            <ol className="m-0 flex list-decimal flex-col gap-1.5 pl-5 text-[13px] leading-snug text-ink-2">
              <li>Open the job application page in Chrome.</li>
              <li>Click the ApplyPilot extension and pick this application.</li>
              <li>Press “Fill this page”, check every answer, then press Submit yourself.</li>
            </ol>
            <span className="text-[13px] leading-snug text-muted">
              Look for “{job.title}” in the extension list. Installing the extension is explained in the README.
            </span>
          </div>
        </div>

        <Card className="flex max-w-md min-w-[280px] flex-1 flex-col gap-4">
          <CardTitle>Your details</CardTitle>
          <p className="m-0 text-sm leading-relaxed text-ink-2">
            Answer once and every application preview uses it. Anything left empty stays empty.
          </p>
          <ProfileForm onSaved={reload} />
        </Card>
      </div>
    </>
  )
}
