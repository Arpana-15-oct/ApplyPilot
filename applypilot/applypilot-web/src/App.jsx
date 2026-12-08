import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { useAuth } from './lib/authContext'
import Assist from './pages/Assist'
import Jobs from './pages/Jobs'
import Login from './pages/Login'
import Tailor from './pages/Tailor'
import Tracker from './pages/Tracker'
import Upload from './pages/Upload'

export default function App() {
  const { user } = useAuth()
  if (user === undefined) return <p className="p-8 text-ink-2">Loading…</p>

  return (
    <Routes>
      <Route path="login" element={<Login />} />
      <Route element={user ? <Layout /> : <Navigate to="/login" replace />}>
        <Route index element={<Upload />} />
        <Route path="jobs" element={<Jobs />} />
        <Route path="tailor/:id" element={<Tailor />} />
        <Route path="assist/:id" element={<Assist />} />
        <Route path="tracker" element={<Tracker />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
