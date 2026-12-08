const $ = (id) => document.getElementById(id)
const state = { apiUrl: 'http://localhost:8000', token: '', draft: '' }

const say = (text, isError = false) => {
  $('message').textContent = text
  $('message').className = isError ? 'error' : ''
}

async function store() {
  await chrome.storage.local.set({ apiUrl: state.apiUrl, token: state.token })
}

async function api(path, { method = 'GET', json, blob } = {}) {
  const res = await fetch(state.apiUrl + path, {
    method,
    headers: { ...(json ? { 'Content-Type': 'application/json' } : {}), ...(state.token ? { Authorization: `Bearer ${state.token}` } : {}) },
    body: json ? JSON.stringify(json) : undefined,
  })
  if (res.status === 401 && state.token) {
    state.token = ''
    await store()
    show('login')
    throw new Error('Your session expired. Please sign in again.')
  }
  if (!res.ok) {
    let detail = ''
    try { detail = (await res.json()).detail } catch { /* not json */ }
    throw new Error(typeof detail === 'string' && detail ? detail : `Something went wrong (${res.status}).`)
  }
  return blob ? res.blob() : res.json()
}

function show(which) {
  $('login').hidden = which !== 'login'
  $('main').hidden = which !== 'main'
  $('signout').hidden = which !== 'main'
}

async function loadApplications() {
  const board = await api('/api/applications')
  const cards = board.columns.flatMap((c) => c.cards).filter((c) => c.tailoring_id && c.status !== 'rejected')
  const select = $('apps')
  select.innerHTML = ''
  if (!cards.length) {
    const o = document.createElement('option')
    o.textContent = 'No tailored resumes yet. Tailor one in ApplyPilot first.'
    select.append(o)
    $('fill').disabled = true
    return
  }
  $('fill').disabled = false
  for (const c of cards) {
    const o = document.createElement('option')
    o.value = c.tailoring_id
    o.textContent = [c.role, c.company].filter(Boolean).join(' at ')
    select.append(o)
  }
}

const toBase64 = (blob) =>
  new Promise((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(String(r.result).split(',')[1])
    r.onerror = reject
    r.readAsDataURL(blob)
  })

const LABELS = {
  first_name: 'First name', last_name: 'Last name', full_name: 'Full name', email: 'Email', phone: 'Phone',
  linkedin: 'LinkedIn', github: 'GitHub', notice_period: 'Notice period', expected_ctc: 'Expected CTC',
  why_this_role: 'Why this role',
}

function list(title, cls, items) {
  if (!items.length) return ''
  return `<h3 class="${cls}">${title}</h3><ul>${items.map((i) => `<li>${i}</li>`).join('')}</ul>`
}

function renderReport(results, autofill) {
  const filled = new Set(), attention = new Set()
  let resume = false
  for (const r of results.map((x) => x.result).filter(Boolean)) {
    r.filled.forEach((k) => filled.add(k))
    r.attention.forEach((k) => attention.add(k))
    resume ||= r.resume
  }
  const why = autofill.fields.find((f) => f.key === 'why_this_role')
  state.draft = why?.draft ?? ''
  const el = $('report')
  el.hidden = false
  const name = (k) => LABELS[k] ?? k
  el.innerHTML =
    (filled.size || resume ? '' : '<p class="warn">Nothing on this page matched. Open the application form itself and try again.</p>') +
    list('Filled for you', 'ok', [...filled].map(name).concat(resume ? ['Resume (PDF attached)'] : [])) +
    list('Please answer yourself (highlighted yellow)', 'warn', [...attention].map(name)) +
    (attention.has('why_this_role') && state.draft
      ? `<div class="draft"><strong>Draft answer</strong><br>${state.draft.replace(/[<>&]/g, '')}<br><button class="link" id="copy">Copy draft</button></div>`
      : '') +
    '<p class="hint">Check every field, then press Submit on the page yourself.</p>'
  $('copy')?.addEventListener('click', async () => {
    await navigator.clipboard.writeText(state.draft)
    say('Draft copied. Edit it in your own words before you submit.')
  })
}

async function fill() {
  say('')
  $('fill').disabled = true
  try {
    const id = $('apps').value
    const autofill = await api(`/api/autofill/${id}`)
    let pdf = null
    try {
      const blob = await api(`/api/tailor/${id}/export.pdf`, { blob: true })
      pdf = { name: 'Resume.pdf', base64: await toBase64(blob) }
    } catch { /* fill the text fields anyway */ }

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
    if (!tab?.id || /^(chrome|edge|about):/.test(tab.url ?? '')) throw new Error('Open the job application page first, then click the extension.')

    // activeTab lets us inject because the person just clicked the extension.
    // First load filler.js into every frame, then call it (both run in the same isolated world).
    await chrome.scripting.executeScript({ target: { tabId: tab.id, allFrames: true }, files: ['filler.js'] })
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id, allFrames: true },
      func: (fields, file) => (typeof applyPilotFill === 'function' ? applyPilotFill(fields, file) : null),
      args: [autofill.fields, pdf],
    })
    renderReport(results, autofill)
  } catch (err) {
    say(err.message, true)
  } finally {
    $('fill').disabled = false
  }
}

async function signin() {
  say('')
  state.apiUrl = $('api').value.trim().replace(/\/$/, '')
  try {
    const r = await api('/api/auth/login', { method: 'POST', json: { email: $('email').value, password: $('password').value } })
    state.token = r.token
    await store()
    show('main')
    await loadApplications()
  } catch (err) {
    say(err.message.includes('fetch') ? `Cannot reach ${state.apiUrl}. Is the backend running?` : err.message, true)
  }
}

async function start() {
  const saved = await chrome.storage.local.get(['apiUrl', 'token'])
  state.apiUrl = saved.apiUrl || state.apiUrl
  state.token = saved.token || ''
  $('api').value = state.apiUrl
  $('signin').addEventListener('click', signin)
  $('fill').addEventListener('click', fill)
  $('signout').addEventListener('click', async () => {
    state.token = ''
    await store()
    $('report').hidden = true
    show('login')
  })
  if (!state.token) return show('login')
  show('main')
  try { await loadApplications() } catch (err) { say(err.message.includes('fetch') ? `Cannot reach ${state.apiUrl}. Is the backend running?` : err.message, true) }
}

start()
