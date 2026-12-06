import { Link } from 'react-router-dom'

/** The brand mark. It always links to "/", which is the home page for visitors and the Counter for a logged-in owner. */
export default function Logo({ className = '' }) {
  return (
    <Link to="/" aria-label="DukaanDost home" className={`flex items-center gap-2.5 no-underline ${className}`}>
      <span className="w-9 h-9 rounded-xl bg-primary-container text-on-primary flex items-center justify-center shrink-0 font-devanagari font-bold text-[18px] leading-none">दु</span>
      <span className="font-title-sm text-title-sm text-ink-900 font-extrabold tracking-tight">DukaanDost</span>
    </Link>
  )
}
