// Runs inside the job application page (injected by popup.js, in every frame).
// It fills only the fields it is told to, never clicks Submit, and never overwrites what is already typed.
// Must stay self-contained: chrome.scripting.executeScript serialises this one function.
function applyPilotFill(fields, pdf) {
  const MATCH = {
    first_name: /first.?name|given.?name|fname|forename/,
    last_name: /last.?name|family.?name|surname|lname/,
    full_name: /full.?name|^name$|\byour name\b|candidate.?name|applicant.?name/,
    email: /e-?mail/,
    phone: /phone|mobile|contact.?(number|no)|telephone/,
    linkedin: /linked.?in/,
    github: /git.?hub/,
    notice_period: /notice/,
    expected_ctc: /(expected|desired|current).{0,20}(ctc|salary|compensation|pay)|salary.{0,12}expectation|\bctc\b/,
    why_this_role: /why.{0,60}(work|role|position|company|interested|join|apply|hire|us\b)|motivation/,
  }
  const SKIP_TYPES = new Set(['hidden', 'password', 'checkbox', 'radio', 'submit', 'button', 'image', 'reset', 'range', 'color'])

  const value = Object.fromEntries(fields.filter((f) => f.state === 'filled' && f.key !== 'resume').map((f) => [f.key, f.value]))
  const full = value.full_name || ''
  if (full) {
    const parts = full.trim().split(/\s+/)
    value.first_name = parts[0]
    value.last_name = parts.slice(1).join(' ')
  }
  const needsAnswer = fields.filter((f) => f.state === 'needs').map((f) => f.key)

  const filled = []
  const attention = [] // fields the person must answer themselves
  const seen = new Set()

  function describe(el) {
    const bits = [el.getAttribute('aria-label'), el.placeholder, el.name, el.id, el.getAttribute('autocomplete'), el.title]
    if (el.labels) for (const l of el.labels) bits.push(l.innerText)
    const by = el.getAttribute('aria-labelledby')
    if (by) for (const id of by.split(/\s+/)) bits.push(document.getElementById(id)?.innerText)
    const wrap = el.closest('label, .field, [class*="field"], [class*="question"], [class*="form-group"]')
    if (wrap) bits.push(wrap.innerText?.slice(0, 120))
    return bits.filter(Boolean).join(' ').toLowerCase().replace(/[*:]/g, ' ')
  }

  function keyFor(el, text) {
    if (el.type === 'email') return 'email'
    if (el.type === 'tel') return 'phone'
    for (const key of ['first_name', 'last_name', 'linkedin', 'github', 'notice_period', 'expected_ctc', 'email', 'phone', 'why_this_role', 'full_name']) {
      if (MATCH[key].test(text)) {
        if (key === 'full_name' && /company|user.?name|last|first|business|school|college/.test(text)) continue
        return key
      }
    }
    return null
  }

  function setValue(el, text) {
    const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text) // works with React and Vue forms
    el.dispatchEvent(new Event('input', { bubbles: true }))
    el.dispatchEvent(new Event('change', { bubbles: true }))
    el.dispatchEvent(new Event('blur', { bubbles: true }))
  }

  const mark = (el, color) => {
    el.style.outline = `2px solid ${color}`
    el.style.outlineOffset = '1px'
  }

  for (const el of document.querySelectorAll('input, textarea')) {
    if (el.disabled || el.readOnly || el.type === 'file' || SKIP_TYPES.has(el.type)) continue
    if (el.offsetParent === null && getComputedStyle(el).position !== 'fixed') continue // not visible
    const key = keyFor(el, describe(el))
    if (!key || seen.has(el)) continue
    seen.add(el)
    if (el.value && el.value.trim()) continue // never overwrite what the person typed

    if (key in value && key !== 'why_this_role') {
      setValue(el, value[key])
      mark(el, '#1a7f4b')
      filled.push(key)
    } else if (needsAnswer.includes(key) || key === 'why_this_role') {
      mark(el, '#d99a00')
      el.title = 'ApplyPilot: please answer this one yourself'
      attention.push(key)
    }
  }

  // Resume upload: attach the tailored PDF to the first resume / CV file box.
  let resume = false
  if (pdf) {
    for (const el of document.querySelectorAll('input[type=file]')) {
      if (!/resume|cv|curriculum/.test(describe(el)) && document.querySelectorAll('input[type=file]').length > 1) continue
      try {
        const bytes = Uint8Array.from(atob(pdf.base64), (c) => c.charCodeAt(0))
        const dt = new DataTransfer()
        dt.items.add(new File([bytes], pdf.name, { type: 'application/pdf' }))
        el.files = dt.files
        el.dispatchEvent(new Event('input', { bubbles: true }))
        el.dispatchEvent(new Event('change', { bubbles: true }))
        resume = true
        break
      } catch {
        // some sites lock the file box; the person can attach the downloaded PDF by hand
      }
    }
  }

  return { filled, attention: [...new Set(attention)], resume }
}
