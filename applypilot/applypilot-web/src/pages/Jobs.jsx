import { useCallback, useEffect, useId, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button, Card, CardTitle, PageTitle, Pill } from '../components/ui'
import { getPreferences, listJobs, refreshJobs, savePreferences, tailorForJob } from '../lib/api'
import { useAsync } from '../lib/useAsync'

const inputClass =
  'w-full rounded-[10px] border border-line-strong bg-white px-3 py-2.5 text-[15px] text-ink placeholder:text-muted'

const TYPES = [
  ['any', 'Jobs and internships'],
  ['internship', 'Internships only'],
  ['fulltime', 'Full-time jobs only'],
]

function matchTone(score) {
  if (score >= 70) return 'ok'
  if (score >= 50) return 'warn'
  return 'neutral'
}

function JobCard({ job, hasResume, onTailor, busy }) {
  return (
    <article className="flex flex-col gap-3 rounded-xl border border-line bg-white p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-1">
          <h3 className="m-0 font-display text-lg font-semibold">{job.title}</h3>
          <span className="text-sm text-ink-2">
            {[job.company, job.location].filter(Boolean).join(' · ')}
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {job.job_type === 'internship' ? <Pill tone="brand">Internship</Pill> : null}
          {job.remote ? <Pill>Remote</Pill> : null}
          <Pill>{job.source}</Pill>
          {job.match !== null ? <Pill tone={matchTone(job.match)}>Match {job.match}</Pill> : null}
        </div>
      </div>

      {job.matched.length > 0 || job.missing.length > 0 ? (
        <div className="flex flex-wrap items-center gap-1.5 text-[13px]">
          {job.matched.map((s) => (
            <Pill key={`m-${s}`} tone="ok">{s}</Pill>
          ))}
          {job.missing.map((s) => (
            <Pill key={`g-${s}`} tone="warn">Missing: {s}</Pill>
          ))}
        </div>
      ) : null}

      {job.snippet ? <p className="m-0 text-sm leading-relaxed text-ink-2">{job.snippet}…</p> : null}

      <div className="flex flex-wrap gap-2">
        <Button variant="primary" disabled={!hasResume || busy} onClick={() => onTailor(job.id)} className="disabled:opacity-50">
          {busy ? 'Tailoring…' : 'Tailor my resume'}
        </Button>
        <Button as="a" href={job.url} target="_blank" rel="noopener noreferrer">
          Open posting
        </Button>
      </div>
    </article>
  )
}

function Preferences({ onFound }) {
  const kwId = useId()
  const locId = useId()
  const typeId = useId()
  const remoteId = useId()
  const [prefs, setPrefs] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [report, setReport] = useState(null)

  useEffect(() => {
    getPreferences()
      .then(setPrefs)
      .catch((err) => setError(err.message))
  }, [])

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setReport(null)
    try {
      await savePreferences(prefs)
      const result = await refreshJobs()
      setReport(result)
      onFound()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!prefs) return <Card>{error ? <p role="alert" className="m-0 text-bad-ink">{error}</p> : <p className="m-0 text-ink-2">Loading…</p>}</Card>

  const set = (key) => (e) => setPrefs((p) => ({ ...p, [key]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  return (
    <Card as="form" onSubmit={submit} className="flex flex-col gap-4">
      <CardTitle>What are you looking for?</CardTitle>
      <div className="grid gap-3 md:grid-cols-[2fr_1fr_1fr]">
        <div className="flex flex-col gap-1.5">
          <label htmlFor={kwId} className="text-sm font-semibold">Keywords</label>
          <input id={kwId} value={prefs.keywords} onChange={set('keywords')} placeholder="python, react, data analyst" className={inputClass} />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor={locId} className="text-sm font-semibold">
            Location <span className="font-normal text-muted">(optional)</span>
          </label>
          <input id={locId} value={prefs.location} onChange={set('location')} placeholder="Bengaluru" className={inputClass} />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor={typeId} className="text-sm font-semibold">Type</label>
          <select id={typeId} value={prefs.job_type} onChange={set('job_type')} className={`${inputClass} min-h-11`}>
            {TYPES.map(([v, l]) => (
              <option key={v} value={v}>{l}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <label htmlFor={remoteId} className="flex cursor-pointer items-center gap-2 text-sm">
          <input id={remoteId} type="checkbox" checked={prefs.remote_only} onChange={set('remote_only')} className="h-4 w-4" />
          Remote only
        </label>
        <Button variant="primary" type="submit" disabled={busy} className="min-h-12 px-6 text-[15px] disabled:opacity-50">
          {busy ? 'Searching job boards…' : 'Save and find jobs'}
        </Button>
        <span className="text-[13px] text-muted">New jobs are also fetched in the background every few hours.</span>
      </div>

      {error ? <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">{error}</p> : null}

      {report ? (
        <div role="status" className="flex flex-col gap-2 rounded-lg bg-brand-soft px-3 py-3 text-sm">
          <span className="font-semibold">
            {report.added > 0 ? `${report.added} new jobs added.` : 'No new jobs this time.'} {report.found} matched your search.
          </span>
          <ul className="m-0 list-none p-0 text-[13px] text-ink-2">
            {Object.entries(report.sources).map(([name, status]) => (
              <li key={name}>
                {name}: {status}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </Card>
  )
}

export default function Jobs() {
  const navigate = useNavigate()
  const searchId = useId()
  const [q, setQ] = useState('')
  const [type, setType] = useState('any')
  const [tailoringId, setTailoringId] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(() => listJobs({ q, type }), [q, type])
  const { loading, error: loadError, data, reload } = useAsync(load)

  async function tailor(id) {
    setTailoringId(id)
    setError('')
    try {
      const result = await tailorForJob(id)
      navigate(`/tailor/${result.id}`)
    } catch (err) {
      setError(err.message)
      setTailoringId(null)
    }
  }

  return (
    <>
      <PageTitle sub="We look through public job boards for you and show how well each one matches your resume.">
        Find jobs and internships
      </PageTitle>

      <Preferences onFound={reload} />

      {data && !data.has_resume ? (
        <p className="m-0 rounded-lg bg-warn-tint px-3 py-2.5 text-sm text-warn-ink">
          Upload your resume first to see match scores and tailor it. <Link to="/" className="font-semibold underline">Upload resume</Link>
        </p>
      ) : null}

      <div className="flex flex-wrap items-end gap-3">
        <div className="flex min-w-[220px] flex-1 flex-col gap-1.5">
          <label htmlFor={searchId} className="text-sm font-semibold">Search inside results</label>
          <input id={searchId} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Company or title" className={inputClass} />
        </div>
        <div className="flex gap-1.5" role="group" aria-label="Job type">
          {TYPES.map(([v, l]) => (
            <Button key={v} variant={type === v ? 'primary' : 'secondary'} aria-pressed={type === v} onClick={() => setType(v)}>
              {l}
            </Button>
          ))}
        </div>
        {data ? <span className="pb-3 text-[13px] text-muted">{data.total} jobs</span> : null}
      </div>

      {error ? <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">{error}</p> : null}
      {loadError ? <p role="alert" className="text-bad-ink">{loadError.message}</p> : null}
      {loading && !data ? <p className="text-ink-2">Loading jobs…</p> : null}

      {data && data.jobs.length === 0 ? (
        <Card className="text-[15px] text-ink-2">
          No jobs yet. Add a few keywords above and press “Save and find jobs”.
        </Card>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        {(data?.jobs ?? []).map((job) => (
          <JobCard key={job.id} job={job} hasResume={data.has_resume} onTailor={tailor} busy={tailoringId === job.id} />
        ))}
      </div>
    </>
  )
}
