const buttonStyles = {
  primary: 'bg-brand text-white hover:bg-brand-ink border border-transparent',
  secondary: 'bg-white text-ink border border-line-strong hover:bg-canvas',
  light: 'bg-white text-ink border border-transparent hover:bg-brand-soft',
  ghostDark: 'bg-transparent text-white border border-[#4a505c] hover:bg-white/10',
}

export function Button({ variant = 'secondary', className = '', as: Tag = 'button', ...props }) {
  const extra = Tag === 'button' ? { type: 'button' } : {}
  return (
    <Tag
      {...extra}
      {...props}
      className={`inline-flex min-h-11 cursor-pointer items-center justify-center rounded-[10px] px-4 text-sm font-semibold no-underline transition-colors ${buttonStyles[variant]} ${className}`}
    />
  )
}

const pillStyles = {
  brand: 'bg-brand-tint text-brand-ink',
  neutral: 'bg-column text-ink-2',
  ok: 'bg-ok-tint text-ok-ink',
  warn: 'bg-warn-tint text-warn-ink',
  bad: 'bg-bad-tint text-bad-ink',
}

export function Pill({ tone = 'neutral', children, className = '' }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${pillStyles[tone]} ${className}`}
    >
      {children}
    </span>
  )
}

export function Card({ as: Tag = 'section', className = '', ...props }) {
  return (
    <Tag
      {...props}
      className={`rounded-xl border border-line bg-white p-5 ${className}`}
    />
  )
}

export function CardTitle({ children }) {
  return <h2 className="m-0 font-display text-lg font-semibold">{children}</h2>
}

export function PageTitle({ children, sub }) {
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <h1 className="m-0 font-display text-[28px] leading-tight font-semibold tracking-tight sm:text-[32px]">
        {children}
      </h1>
      {sub ? <span className="text-[15px] text-ink-2">{sub}</span> : null}
    </div>
  )
}

export function Icon({ name, size = 16, label }) {
  const common = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 2.4,
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
    ...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true }),
  }
  const paths = {
    check: <path d="M20 6 9 17l-5-5" />,
    alert: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 8v5" />
        <path d="M12 16h.01" />
      </>
    ),
    block: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="m5.6 5.6 12.8 12.8" />
      </>
    ),
    arrow: (
      <>
        <path d="M5 12h14" />
        <path d="m13 6 6 6-6 6" />
      </>
    ),
    send: (
      <>
        <path d="M22 2 11 13" />
        <path d="M22 2 15 22l-4-9-9-4 20-7z" />
      </>
    ),
    user: (
      <>
        <circle cx="12" cy="8" r="4" />
        <path d="M4 21c0-4 4-6 8-6s8 2 8 6" />
      </>
    ),
    upload: (
      <>
        <path d="M12 16V4" />
        <path d="m7 9 5-5 5 5" />
        <path d="M4 20h16" />
      </>
    ),
  }
  return <svg {...common}>{paths[name]}</svg>
}
