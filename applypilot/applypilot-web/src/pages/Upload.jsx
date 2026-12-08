import { useEffect, useId, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button, Card, CardTitle, Icon, PageTitle } from '../components/ui'
import { createTailoring, getLatestResume, uploadResume } from '../lib/api'

const inputClass =
  'w-full rounded-[10px] border border-line-strong bg-white px-3 py-2.5 text-[15px] text-ink placeholder:text-muted'

export default function Upload() {
  const navigate = useNavigate()
  const fileId = useId()
  const jdId = useId()
  const titleId = useId()
  const companyId = useId()

  const [file, setFile] = useState(null)
  const [latest, setLatest] = useState(null) // resume uploaded earlier, reused if you pick no new file
  const [jd, setJd] = useState('')
  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getLatestResume()
      .then(setLatest)
      .catch(() => {}) // not fatal: the error shows on submit if the server is down
  }, [])

  const hasResume = file !== null || latest !== null
  const ready = hasResume && jd.trim().length > 0 && !busy

  async function onSubmit(e) {
    e.preventDefault()
    if (!ready) return
    setBusy(true)
    setError('')
    try {
      const resume = file ? await uploadResume(file) : latest
      const result = await createTailoring({
        description: jd,
        resume_id: resume.id,
        title: title.trim() || undefined,
        company: company.trim() || undefined,
      })
      navigate(`/tailor/${result.id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const fileLabel = file ? file.name : latest ? `Using your last resume: ${latest.filename}` : 'Choose a PDF, DOCX or TXT file'

  return (
    <>
      <PageTitle sub="Upload your resume once, paste a job description, and get a tailored version you can trust.">
        Start a new application
      </PageTitle>

      <form onSubmit={onSubmit} className="grid items-start gap-5 lg:grid-cols-2">
        <Card className="flex flex-col gap-4">
          <CardTitle>1. Your resume</CardTitle>
          <label
            htmlFor={fileId}
            className="flex min-h-[180px] cursor-pointer flex-col items-center justify-center gap-2 rounded-[10px] border border-dashed border-line-strong bg-canvas p-6 text-center hover:bg-brand-soft"
          >
            <span className="text-brand-ink">
              <Icon name="upload" size={28} />
            </span>
            <span className="text-[15px] font-semibold break-all">{fileLabel}</span>
            <span className="text-[13px] text-muted">
              {latest && !file ? 'Click to upload a different one. ' : ''}Your original file is never changed.
            </span>
          </label>
          <input
            id={fileId}
            type="file"
            accept=".pdf,.docx,.txt"
            className="sr-only"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </Card>

        <Card className="flex flex-col gap-4">
          <CardTitle>2. The job</CardTitle>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <label htmlFor={titleId} className="text-sm font-semibold">
                Job title <span className="font-normal text-muted">(optional)</span>
              </label>
              <input id={titleId} value={title} onChange={(e) => setTitle(e.target.value)} className={inputClass} />
            </div>
            <div className="flex flex-col gap-1.5">
              <label htmlFor={companyId} className="text-sm font-semibold">
                Company <span className="font-normal text-muted">(optional)</span>
              </label>
              <input id={companyId} value={company} onChange={(e) => setCompany(e.target.value)} className={inputClass} />
            </div>
          </div>
          <label htmlFor={jdId} className="text-sm font-semibold">
            Paste the job description
          </label>
          <textarea
            id={jdId}
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            rows={8}
            placeholder="Paste the full job description here"
            className={`${inputClass} resize-y leading-relaxed`}
          />
        </Card>

        <div className="flex flex-col gap-3 lg:col-span-2">
          <div className="flex flex-wrap items-center gap-4">
            <Button
              variant="primary"
              type="submit"
              disabled={!ready}
              className="min-h-12 px-6 text-[15px] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {busy ? 'Tailoring…' : 'Tailor my resume'}
            </Button>
            <span className="text-[13px] text-muted">
              {hasResume && jd.trim()
                ? 'Ready. Nothing is sent to any employer.'
                : 'Add your resume and a job description to continue.'}
            </span>
          </div>
          {error ? (
            <p role="alert" className="m-0 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad-ink">
              {error}
            </p>
          ) : null}
        </div>
      </form>
    </>
  )
}
