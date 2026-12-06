import { Link } from 'react-router-dom'
import Logo from '../components/Logo'
import { useAuth } from '../store/auth'

export default function NotFound() {
  const authed = useAuth((s) => s.status === 'authed')
  const primary = 'h-12 px-6 rounded-[14px] bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center justify-center hover:bg-primary'
  const ghost = 'h-12 px-6 rounded-[14px] bg-surface border border-strong-border font-label-lg text-label-lg inline-flex items-center justify-center hover:bg-sunken'
  return (
    <main className="min-h-screen bg-background flex items-center justify-center px-margin">
      <div className="w-full max-w-[440px] text-center">
        <div className="flex justify-center mb-8"><Logo /></div>
        <div className="bg-surface border border-hairline rounded-[28px] ambient-card px-space-lg py-10">
          <div className="flex items-center justify-center gap-1 font-display-lg text-[56px] leading-none tracking-tight" aria-label="404">
            4<span className="inline-flex w-[52px] h-[52px] rounded-full bg-secondary-container text-on-secondary-container items-center justify-center text-[28px] font-bold">₹</span>4
          </div>
          <h1 className="font-headline-md text-headline-md mt-6">We can't find that page</h1>
          <p className="font-body-md text-body-md text-ink-600 mt-1.5">This link may be old or moved. Your ledger is safe.</p>
          <div className="mt-7 flex flex-col sm:flex-row gap-3 justify-center">
            {authed ? (<><Link to="/" className={primary}>Back to Counter</Link><Link to="/dues" className={ghost}>Go to Dues</Link></>)
                    : (<><Link to="/" className={primary}>Back to home</Link><Link to="/login" className={ghost}>Log in</Link></>)}
          </div>
        </div>
      </div>
    </main>
  )
}
