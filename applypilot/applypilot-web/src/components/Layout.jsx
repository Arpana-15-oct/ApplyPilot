import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/authContext'
import { Icon } from './ui'

const links = [
  { to: '/', label: 'New application', end: true },
  { to: '/jobs', label: 'Find jobs' },
  { to: '/tracker', label: 'Tracker' },
]

function navClass({ isActive }) {
  return `rounded-lg px-3.5 py-2.5 text-sm no-underline ${
    isActive ? 'bg-brand-tint font-semibold text-brand-ink' : 'font-medium text-ink-2 hover:bg-canvas'
  }`
}

export default function Layout() {
  const { user, signOut } = useAuth()
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-center gap-x-8 gap-y-3 px-6 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-[30px] w-[30px] items-center justify-center rounded-lg bg-brand text-white">
              <Icon name="send" size={18} />
            </div>
            <span className="font-display text-xl font-semibold tracking-tight">ApplyPilot</span>
          </div>
          <nav aria-label="Main" className="flex flex-wrap gap-1">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end} className={navClass}>
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-sm text-ink-2 sm:inline">{user.name || user.email}</span>
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-line text-ink-2">
              <Icon name="user" size={18} label="Your account" />
            </div>
            <button
              type="button"
              onClick={signOut}
              className="min-h-11 cursor-pointer rounded-lg border border-line-strong bg-white px-3 text-sm font-semibold text-ink-2 hover:bg-canvas"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto flex max-w-[1360px] flex-col gap-6 px-6 pt-7 pb-12">
        <Outlet />
      </main>
    </div>
  )
}
