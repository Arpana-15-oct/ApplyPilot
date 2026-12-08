import { useState } from 'react'
import { Button, Icon, Pill } from './ui'

const frame = {
  verified: 'border-line',
  needs_input: 'border-warn-line',
  blocked: 'border-bad-line',
}

function StatusPill({ status }) {
  if (status === 'verified') {
    return (
      <Pill tone="ok">
        <Icon name="check" size={14} /> Verified against your resume
      </Pill>
    )
  }
  if (status === 'needs_input') {
    return (
      <Pill tone="warn">
        <Icon name="alert" size={14} /> Needs your confirmation
      </Pill>
    )
  }
  return (
    <Pill tone="bad">
      <Icon name="block" size={14} /> Blocked by truthfulness check
    </Pill>
  )
}

function Label({ children, tone = 'muted' }) {
  return (
    <span
      className={`text-xs font-semibold tracking-wider uppercase ${
        tone === 'brand' ? 'text-brand-ink' : 'text-muted'
      }`}
    >
      {children}
    </span>
  )
}

// onDecide(id, decision, text?) must return a promise that resolves to true when the server accepted it.
export default function SuggestionCard({ s, decision, text, error, onDecide }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(text)

  function startEdit() {
    setDraft(text)
    setEditing(true)
  }

  async function saveEdit() {
    const clean = draft.trim()
    if (!clean) return
    const ok = await onDecide(s.id, 'accepted', clean)
    if (ok) setEditing(false) // if the server refused, stay open so the person can fix the line
  }

  return (
    <article className={`flex flex-col gap-3 rounded-[10px] border p-4 ${frame[s.status]}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[13px] font-semibold text-ink-2">{s.section}</span>
        <StatusPill status={s.status} />
      </div>

      {s.status === 'verified' && (
        <>
          <div className="flex flex-col gap-1">
            <Label>Your bullet</Label>
            <p className="m-0 text-[15px] leading-relaxed text-muted">{s.original}</p>
          </div>
          <div className="flex flex-col gap-1 rounded-lg bg-brand-soft p-3">
            <Label tone="brand">Suggested</Label>
            {editing ? (
              <>
                <label htmlFor={`edit-${s.id}`} className="sr-only">
                  Edit suggested bullet
                </label>
                <textarea
                  id={`edit-${s.id}`}
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  rows={3}
                  className="w-full resize-y rounded-lg border border-line-strong bg-white p-2.5 text-[15px] leading-relaxed text-ink"
                />
              </>
            ) : (
              <p className="m-0 text-[15px] leading-relaxed text-ink">{text}</p>
            )}
          </div>
          {s.trace ? <span className="text-[13px] text-muted">{s.trace}</span> : null}
          {decision === 'original' && (
            <span className="text-[13px] font-semibold text-ink-2">Keeping your original bullet.</span>
          )}
          {error ? (
            <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm leading-relaxed text-bad-ink">
              {error}
            </p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            {editing ? (
              <>
                <Button variant="primary" onClick={saveEdit}>
                  Save and accept
                </Button>
                <Button onClick={() => setEditing(false)}>Cancel</Button>
              </>
            ) : (
              <>
                <Button
                  variant={decision === 'accepted' ? 'primary' : 'secondary'}
                  aria-pressed={decision === 'accepted'}
                  onClick={() => onDecide(s.id, 'accepted')}
                >
                  {decision === 'accepted' ? 'Accepted' : 'Accept'}
                </Button>
                <Button onClick={startEdit}>Edit</Button>
                <Button aria-pressed={decision === 'original'} onClick={() => onDecide(s.id, 'original')}>
                  Keep original
                </Button>
              </>
            )}
          </div>
        </>
      )}

      {s.status === 'needs_input' && (
        <>
          <div className="flex flex-col gap-1">
            <Label>Your bullet</Label>
            <p className="m-0 text-[15px] leading-relaxed text-muted">{s.original}</p>
          </div>
          <div className="flex flex-col gap-1 rounded-lg bg-brand-soft p-3">
            <Label tone="brand">Suggested</Label>
            <p className="m-0 text-[15px] leading-relaxed text-ink">{s.suggested}</p>
          </div>
          <p className="m-0 rounded-lg bg-warn-tint px-3 py-2.5 text-sm leading-relaxed text-warn-ink">
            {s.warning}
          </p>
          {decision === 'skipped' && (
            <span className="text-[13px] font-semibold text-ink-2">Skipped. This line will not be added.</span>
          )}
          {error ? (
            <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm leading-relaxed text-bad-ink">
              {error}
            </p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            <Button
              variant={decision === 'accepted' ? 'primary' : 'secondary'}
              aria-pressed={decision === 'accepted'}
              onClick={() => onDecide(s.id, 'accepted')}
            >
              {decision === 'accepted' ? 'Confirmed and added' : 'Yes, I have used it'}
            </Button>
            <Button aria-pressed={decision === 'skipped'} onClick={() => onDecide(s.id, 'skipped')}>
              Skip this line
            </Button>
          </div>
        </>
      )}

      {s.status === 'blocked' && (
        <>
          <p className="m-0 text-[15px] leading-relaxed text-muted line-through">{s.suggested}</p>
          <p className="m-0 text-sm leading-relaxed text-ink-2">
            {s.reason ?? 'This line claims something your resume does not support, so it cannot be added.'}
          </p>
        </>
      )}
    </article>
  )
}
