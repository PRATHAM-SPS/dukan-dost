import { NavLink } from 'react-router-dom'
import Icon from './Icon'
import Logo from './Logo'
import OfflineBanner from './OfflineBanner'
import { useAuth } from '../store/auth'

const NAV = [['/', 'storefront', 'Counter'], ['/dues', 'receipt_long', 'Dues'], ['/orders', 'local_shipping', 'Orders'], ['/settings', 'settings', 'Settings']]

/** Top bar (desktop nav), phone bottom tab bar and page padding for the four owner pages. */
export default function AppShell({ children }) {
  const shop = useAuth((s) => s.me?.shop), logout = useAuth((s) => s.logout)
  return (
    <div className="min-h-screen pb-24 md:pb-10">
      <OfflineBanner />
      <header className="bg-surface border-b border-hairline sticky top-0 z-40 w-full">
        <div className="max-w-6xl mx-auto flex items-center gap-3 px-margin md:px-margin-desktop py-3">
          <Logo />
          <nav aria-label="Pages" className="hidden md:flex gap-1 bg-sunken p-1 rounded-full ml-6">
            {NAV.map(([to, , label]) => (
              <NavLink key={to} to={to} end={to === '/'}
                className={({ isActive }) => `px-4 py-1.5 rounded-full font-label-md text-label-md no-underline ${isActive ? 'bg-surface text-ink-900 ambient-card' : 'text-ink-600 hover:text-ink-900'}`}>{label}</NavLink>
            ))}
          </nav>
          <div className="flex-1" />
          <NavLink to="/settings" className="flex items-center gap-1.5 bg-tea-50 text-primary px-3 py-1.5 rounded-full no-underline max-w-[50%]">
            <Icon name="storefront" className="text-[16px]" />
            <span className="font-label-sm text-label-sm truncate">{shop || 'My shop'}</span>
          </NavLink>
          <button type="button" onClick={logout} aria-label="Log out" title="Log out"
            className="shrink-0 min-h-[40px] min-w-[40px] px-2.5 md:px-3.5 rounded-full border border-strong-border text-ink-600 hover:text-error hover:border-error hover:bg-error-bg inline-flex items-center justify-center gap-1.5 font-label-md text-label-md">
            <Icon name="logout" className="text-[18px]" /><span className="hidden md:inline">Log out</span>
          </button>
        </div>
      </header>
      {children}
      <nav aria-label="Pages" className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-surface/95 backdrop-blur border-t border-hairline px-3 py-1.5 flex">
        {NAV.map(([to, icon, label]) => (
          <NavLink key={to} to={to} end={to === '/'}
            className={({ isActive }) => `flex-1 flex flex-col items-center gap-0.5 py-1.5 rounded-xl no-underline font-label-sm text-label-sm ${isActive ? 'bg-tea-100 text-primary' : 'text-ink-400'}`}>
            {({ isActive }) => (<><Icon name={icon} fill={isActive} />{label}</>)}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
