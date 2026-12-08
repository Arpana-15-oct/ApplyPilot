import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import SuggestionCard from '../components/SuggestionCard'
import { Button, Card, CardTitle, PageTitle } from '../components/ui'
import { decideSuggestion, downloadPdf, exportResume, getTailoring, markApplied } from '../lib/api'
import { useAsync } from '../lib/useAsync'

const markStyle = {
  match: 'rounded bg-brand-tint px-1.5 py-px text-brand-ink',
  gap: 'rounded bg-warn-tint px-1.5 py-px text-warn-ink',
}

function Description({ paragraphs }) {
  return paragraphs.map((parts, i) => (
    <p key={i} className="m-0 text-[15px] leading-[1.7] text-[#232831]">
      {parts.map((part, j) =>
        part.kind === 'text' ? (
          <span key={j}>{part.text}</span>
        ) : (
          <mark key={j} className={markStyle[part.kind]}>
            {part.text}
          </mark>
        ),
      )}
    </p>
  ))
}

function Legend({ color, children }) {
  return (
    <span className="flex items-center gap-2">
      <span className={`inline-block h-3 w-3 rounded-[3px] border ${color}`} />
      {children}
    </span>
  )
}

function ScoreBar({ label, value, color }) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex justify-between text-[13px] text-ink-2">
        <span>{label}</span>
        <span>{value}</span>
      </div>
      <div
        className="h-2 rounded-full bg-line"
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={value}
      >
        <div className={`h-2 rounded-full transition-[width] duration-300 ${color}`} style={{ width: `${value}%` }} />
      </div>
    </div>
  )
}

// Loads the tailoring from the backend, then hands it to TailorView.
export default function Tailor() {
  const { id } = useParams()
  const load = useCallback(() => getTailoring(id), [id])
  const { loading, error, data } = useAsync(load)

  if (loading) return <p className="text-ink-2">Loading your tailored resume…</p>
  if (error) return <p role="alert" className="text-bad-ink">{error.message}</p>
  return <TailorView key={id} initial={data} />
}

function TailorView({ initial }) {
  const [data, setData] = useState(initial)
  const [errors, setErrors] = useState({}) // suggestion id -> message
  const [applied, setApplied] = useState(false)
  const [actionError, setActionError] = useState('')

  const { job, suggestions, score, skillGaps, decisions, edits } = data
  const acceptedCount = Object.values(decisions).filter((d) => d === 'accepted').length

  // The server checks truthfulness and recalculates the score; we just show what it returns.
  async function decide(sid, decision, text) {
    try {
      const next = await decideSuggestion(data.id, { suggestion_id: sid, decision, text })
      setData(next)
      setErrors((prev) => ({ ...prev, [sid]: '' }))
      return true
    } catch (err) {
      const details = (err.issues ?? []).map((i) => i.message).join(' ')
      setErrors((prev) => ({ ...prev, [sid]: `${err.message} ${details}`.trim() }))
      return false
    }
  }

  function save(blob, filename) {
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    link.click()
    URL.revokeObjectURL(url)
  }

  async function download(kind) {
    setActionError('')
    try {
      if (kind === 'pdf') {
        const { filename, blob } = await downloadPdf(data.id)
        save(blob, filename)
      } else {
        const { filename, text } = await exportResume(data.id)
        save(new Blob([text], { type: 'text/plain' }), filename)
      }
    } catch (err) {
      setActionError(err.message)
    }
  }

  async function submitted() {
    setActionError('')
    try {
      await markApplied(data.id)
      setApplied(true)
    } catch (err) {
      setActionError(err.message)
    }
  }

  const subtitle = [job.company, job.location, job.source].filter(Boolean).join(' · ')

  return (
    <>
      <PageTitle sub={subtitle}>{job.title}</PageTitle>

      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.7fr)_minmax(0,1fr)]">
        <Card aria-label="Job description" className="flex flex-col gap-4">
          <div className="flex items-center justify-between gap-3">
            <CardTitle>Job description</CardTitle>
            <span className="text-[13px] text-muted">{job.matchedCount + job.gapCount} keywords found</span>
          </div>
          <Description paragraphs={job.description} />
          <div className="flex flex-wrap gap-4 border-t border-line pt-3 text-[13px] text-ink-2">
            <Legend color="border-[#aeb6f2] bg-brand-tint">In your resume ({job.matchedCount})</Legend>
            <Legend color="border-warn-line bg-warn-tint">Missing ({job.gapCount})</Legend>
          </div>
        </Card>

        <Card aria-label="Tailored resume suggestions" className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle>Suggested changes</CardTitle>
            <span className="text-[13px] text-muted">
              {suggestions.length} suggestions · {acceptedCount} accepted
            </span>
          </div>
          {suggestions.length === 0 ? (
            <p className="m-0 text-[15px] leading-relaxed text-ink-2">
              No safe rewrites found for this job. Your resume already covers what it can, or the missing skills
              do not fit any of your bullets.
            </p>
          ) : null}
          {suggestions.map((s) => (
            <SuggestionCard
              key={s.id}
              s={s}
              decision={decisions[s.id]}
              text={edits[s.id] ?? s.suggested}
              error={errors[s.id]}
              onDecide={decide}
            />
          ))}
        </Card>

        <aside aria-label="Score and apply" className="flex flex-col gap-5">
          <Card className="flex flex-col gap-4">
            <CardTitle>ATS match score</CardTitle>
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="font-display text-5xl font-bold tracking-tight text-muted">{score.before}</span>
              <span className="text-muted">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12h14" />
                  <path d="m13 6 6 6-6 6" />
                </svg>
              </span>
              <span aria-live="polite" className="font-display text-5xl font-bold tracking-tight text-ok-ink">
                {data.scoreNow}
              </span>
              <span className="text-[13px] text-muted">out of 100</span>
            </div>
            <div className="flex flex-col gap-2.5">
              <ScoreBar label="Before tailoring" value={score.before} color="bg-[#7c8493]" />
              <ScoreBar label="After accepted changes" value={data.scoreNow} color="bg-ok" />
            </div>
            <p className="m-0 text-[13px] leading-normal text-muted">
              You can reach {score.max} if you accept everything that is true for you. The score is a guide, not a
              guarantee of an interview.
            </p>
          </Card>

          <Card className="flex flex-col gap-3">
            <CardTitle>Skill gaps</CardTitle>
            {skillGaps.length === 0 ? (
              <p className="m-0 text-sm text-ink-2">Your resume covers every skill this job lists.</p>
            ) : (
              <ul className="m-0 list-none p-0">
                {skillGaps.map((g, i) => (
                  <li
                    key={g.name}
                    className={`flex items-center justify-between gap-3 py-2.5 ${
                      i < skillGaps.length - 1 ? 'border-b border-line' : ''
                    }`}
                  >
                    <span className="text-sm font-semibold">{g.name}</span>
                    <span className="text-right text-[13px] text-muted">{g.hint}</span>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <section className="flex flex-col gap-3.5 rounded-xl bg-ink p-5">
            <h2 className="m-0 font-display text-lg font-semibold text-white">Ready to apply?</h2>
            <p className="m-0 text-sm leading-relaxed text-[#d3d7de]">
              Download your tailored resume, apply on the job site yourself (the browser extension can fill the
              form), then tell us. Nothing is ever submitted for you.
            </p>
            <Button variant="light" className="min-h-12" onClick={() => download('pdf')}>
              Download tailored resume (PDF)
            </Button>
            <Button variant="ghostDark" onClick={() => download('txt')}>
              Download as plain text
            </Button>
            {job.url ? (
              <Button as="a" href={job.url} target="_blank" rel="noopener noreferrer" variant="ghostDark">
                Open the job posting
              </Button>
            ) : null}
            <Button as={Link} to={`/assist/${data.id}`} variant="ghostDark">
              See what autofill would fill
            </Button>
            {applied ? (
              <p role="status" className="m-0 rounded-lg bg-white/10 px-3 py-2.5 text-sm text-white">
                Added to your tracker as Applied.{' '}
                <Link to="/tracker" className="font-semibold text-white underline">
                  Open tracker
                </Link>
              </p>
            ) : (
              <Button variant="ghostDark" onClick={submitted}>
                I submitted it, mark as applied
              </Button>
            )}
            {actionError ? (
              <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">
                {actionError}
              </p>
            ) : null}
          </section>
        </aside>
      </div>
    </>
  )
}
