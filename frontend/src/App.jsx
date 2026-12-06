import { useEffect } from 'react'
import { Navigate, Route, Routes, useLocation, useSearchParams } from 'react-router-dom'
import { useAuth } from './store/auth'
import Toast from './components/Toast'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Register from './pages/Register'
import Counter from './pages/Counter'
import Dues from './pages/Dues'
import Orders from './pages/Orders'
import Settings from './pages/Settings'
import NotFound from './pages/NotFound'

function Splash() {
  return <div className="min-h-screen flex items-center justify-center text-ink-400 font-label-md" role="status">Loading…</div>
}

/** Owner-only page: guests go to /login and come back after logging in. */
function RequireAuth({ children }) {
  const { status, expired } = useAuth()
  const loc = useLocation()
  if (status === 'loading') return <Splash />
  if (status === 'guest') return <Navigate replace to={`/login?next=${encodeURIComponent(loc.pathname)}${expired ? '&expired=1' : ''}`} />
  return children
}

/** Login and Register are for guests; a logged-in owner is sent on (to ?next= or the Counter). */
function GuestOnly({ children }) {
  const status = useAuth((s) => s.status)
  const [params] = useSearchParams()
  if (status === 'loading') return <Splash />
  if (status === 'authed') {
    const next = params.get('next')
    return <Navigate replace to={next && next.startsWith('/') && !next.startsWith('//') ? next : '/'} />
  }
  return children
}

/** "/" is the product page for visitors and the Counter for the logged-in owner. */
function Home() {
  const status = useAuth((s) => s.status)
  if (status === 'loading') return <Splash />
  return status === 'authed' ? <Counter /> : <Landing />
}

export default function App() {
  const init = useAuth((s) => s.init)
  useEffect(() => { init() }, [init])
  return (
    <>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
        <Route path="/register" element={<GuestOnly><Register /></GuestOnly>} />
        <Route path="/dues" element={<RequireAuth><Dues /></RequireAuth>} />
        <Route path="/orders" element={<RequireAuth><Orders /></RequireAuth>} />
        <Route path="/settings" element={<RequireAuth><Settings /></RequireAuth>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      <Toast />
    </>
  )
}
