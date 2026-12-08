import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { Button, Card, CardTitle, PageTitle, Pill } from '../components/ui'
import { addApplication, getTracker, updateApplication } from '../lib/api'
import { useAsync } from '../lib/useAsync'

const STATUS_OPTIONS = [
  ['saved', 'Saved'],
  ['applied', 'Applied'],
  ['callback', 'Callback'],
  ['interview', 'Interview'],
  ['offer', 'Offer'],
  ['rejected', 'Rejected'],
]

const inputClass =
  'w-full rounded-[10px] border border-line-strong bg-white px-3 py-2.5 text-[15px] text-ink placeholder:text-muted'

function CardItem({ card, onMove }) {
  const selectId = useId()
  return (
    <article className="flex flex-col gap-2 rounded-[10px] border border-line bg-white p-3.5">
      <span className="text-[15px] font-semibold">{card.role}</span>
      <span className="text-[13px] text-muted">
        {[card.company, card.source].filter(Boolean).join(' · ')}
      </span>
      {card.tags.length > 0 ? (
        <div className="flex flex-wrap gap-1.5">
          {card.tags.map((t) => (
            <Pill key={t.text} tone={t.tone}>
              {t.text}
            </Pill>
          ))}
        </div>
      ) : null}
      {card.note ? <span className="text-[13px] text-muted">{card.note}</span> : null}
      {card.tailoring_id || card.url ? (
        <div className="flex flex-wrap gap-x-3 gap-y-1 text-[13px] font-semibold">
          {card.tailoring_id ? (
            <Link to={`/tailor/${card.tailoring_id}`} className="text-brand-ink">Resume</Link>
          ) : null}
          {card.tailoring_id ? (
            <Link to={`/assist/${card.tailoring_id}`} className="text-brand-ink">Apply assist</Link>
          ) : null}
          {card.url ? (
            <a href={card.url} target="_blank" rel="noopener noreferrer" className="text-brand-ink">Posting</a>
          ) : null}
        </div>
      ) : null}
      {card.alert ? (
        <div className="rounded-lg bg-warn-tint px-2.5 py-2 text-[13px] font-semibold text-warn-ink">
          {card.alert}
        </div>
      ) : null}
      {card.actionType === 'reply' ? (
        <Button className="text-[13px]" onClick={() => onMove(card.id, 'callback')}>
          {card.action}
        </Button>
      ) : null}
      <label htmlFor={selectId} className="sr-only">
        Move {card.role} to another stage
      </label>
      <select
        id={selectId}
        value={card.status}
        onChange={(e) => onMove(card.id, e.target.value)}
        className="min-h-11 rounded-[10px] border border-line-strong bg-white px-2 text-[13px] text-ink-2"
      >
        {STATUS_OPTIONS.map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
    </article>
  )
}

function Column({ col, onMove }) {
  return (
    <section aria-label={col.title} className="flex min-w-0 flex-col gap-2.5 rounded-xl bg-column p-3">
      <div className="flex items-center justify-between px-1 pt-1 pb-0.5">
        <h2 className="m-0 text-sm font-semibold">{col.title}</h2>
        <span className="text-[13px] text-muted">{col.count}</span>
      </div>
      {col.cards.map((card) => (
        <CardItem key={card.id} card={card} onMove={onMove} />
      ))}
      {col.more > 0 ? <span className="px-1 py-0.5 text-[13px] text-muted">{col.more} more</span> : null}
    </section>
  )
}

function AddForm({ onAdd, onCancel }) {
  const roleId = useId()
  const companyId = useId()
  const sourceId = useId()
  const [role, setRole] = useState('')
  const [company, setCompany] = useState('')
  const [source, setSource] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onAdd({ role: role.trim(), company: company.trim(), source: source.trim() })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Card as="form" onSubmit={submit} aria-label="Add application" className="flex flex-col gap-4">
      <CardTitle>Add an application you already made</CardTitle>
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="flex flex-col gap-1.5">
          <label htmlFor={roleId} className="text-sm font-semibold">Role</label>
          <input id={roleId} required value={role} onChange={(e) => setRole(e.target.value)} className={inputClass} />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor={companyId} className="text-sm font-semibold">Company</label>
          <input id={companyId} required value={company} onChange={(e) => setCompany(e.target.value)} className={inputClass} />
        </div>
        <div className="flex flex-col gap-1.5">
          <label htmlFor={sourceId} className="text-sm font-semibold">
            Where <span className="font-normal text-muted">(optional)</span>
          </label>
          <input id={sourceId} value={source} onChange={(e) => setSource(e.target.value)} className={inputClass} />
        </div>
      </div>
      {error ? (
        <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">{error}</p>
      ) : null}
      <div className="flex flex-wrap gap-2">
        <Button variant="primary" type="submit" disabled={busy || !role.trim() || !company.trim()} className="disabled:opacity-50">
          {busy ? 'Adding…' : 'Add to Saved'}
        </Button>
        <Button onClick={onCancel}>Cancel</Button>
      </div>
    </Card>
  )
}

export default function Tracker() {
  const { loading, error, data, reload } = useAsync(getTracker)
  const [adding, setAdding] = useState(false)
  const [moveError, setMoveError] = useState('')

  async function move(id, status) {
    setMoveError('')
    try {
      await updateApplication(id, status)
      reload()
    } catch (err) {
      setMoveError(err.message)
    }
  }

  async function add(body) {
    await addApplication(body)
    setAdding(false)
    reload()
  }

  if (loading) return <p className="text-ink-2">Loading your applications…</p>
  if (error) return <p role="alert" className="text-bad-ink">{error.message}</p>

  const isEmpty = data.columns.every((c) => c.count === 0)

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <PageTitle sub="Every application, the resume version you sent, and what happened next.">
          Application tracker
        </PageTitle>
        <Button variant="primary" onClick={() => setAdding(true)} disabled={adding}>
          Add application
        </Button>
      </div>

      {adding ? <AddForm onAdd={add} onCancel={() => setAdding(false)} /> : null}

      {moveError ? (
        <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">{moveError}</p>
      ) : null}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {data.stats.map((s) => (
          <div key={s.label} className="flex flex-col gap-1 rounded-xl border border-line bg-white px-5 py-4">
            <span className="text-[13px] text-muted">{s.label}</span>
            <span className="font-display text-[32px] font-semibold">{s.value}</span>
          </div>
        ))}
      </div>

      {isEmpty ? (
        <Card className="text-[15px] text-ink-2">
          Nothing here yet. Tailor a resume for a job and it shows up in Saved, or add an application by hand.
        </Card>
      ) : null}

      <div className="grid items-start gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {data.columns.map((col) => (
          <Column key={col.id} col={col} onMove={move} />
        ))}
      </div>

      <Card aria-label="What is working" className="flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <CardTitle>What is working for you</CardTitle>
          <span className="text-sm text-ink-2">
            Which wording got replies, based on the outcomes you record here.
          </span>
        </div>
        {data.insights.length === 0 ? (
          <p className="m-0 text-sm text-ink-2">Mark an application as applied and this fills in.</p>
        ) : (
          <div className="flex flex-col gap-3">
            {data.insights.map((row) => (
              <div key={row.label} className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <span className="text-sm font-semibold sm:w-[240px] sm:flex-none">{row.label}</span>
                <div className="h-2.5 min-w-[160px] flex-1 rounded-full bg-line">
                  <div
                    className={`h-2.5 rounded-full ${row.hit / row.total > 0.3 ? 'bg-ok' : 'bg-[#7c8493]'}`}
                    style={{ width: `${Math.round((row.hit / row.total) * 100)}%` }}
                  />
                </div>
                <span className="text-[13px] text-ink-2 sm:w-[140px] sm:flex-none">
                  {row.hit} of {row.total} got replies
                </span>
              </div>
            ))}
          </div>
        )}
        <p className="m-0 text-[13px] leading-normal text-muted">
          Small numbers, so treat this as a hint rather than proof.
        </p>
      </Card>
    </>
  )
}
