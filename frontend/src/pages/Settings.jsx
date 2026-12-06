import { useEffect } from 'react'
import AppShell from '../components/AppShell'
import { PillBar, SideNav, SECTION_IDS } from '../components/settings/SectionNav'
import Shop from '../components/settings/Shop'
import Language from '../components/settings/Language'
import Wake from '../components/settings/Wake'
import Voice from '../components/settings/Voice'
import Dealers from '../components/settings/Dealers'
import Privacy from '../components/settings/Privacy'
import About from '../components/settings/About'
import SaveBar from '../components/settings/SaveBar'
import { useScrollSpy } from '../hooks/useScrollSpy'
import { useUnsavedWarning } from '../hooks/useUnsavedWarning'
import { useSettings } from '../store/settings'

export default function Settings() {
  const status = useSettings((s) => s.status), loadError = useSettings((s) => s.loadError)
  useEffect(() => {
    useSettings.getState().load()
    return () => useSettings.getState().reset()
  }, [])
  useUnsavedWarning()
  const current = useScrollSpy(SECTION_IDS, status)

  return (
    <AppShell>
      <div className="pb-24 md:pb-20">
        <PillBar current={current} />
        <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop pt-5 md:pt-8 md:flex md:gap-10 md:items-start">
          <SideNav current={current} />
          <main className="flex-1 min-w-0 md:max-w-[820px] grid gap-5">
            {status === 'ready' && (<><Shop /><Language /><Wake /><Voice /><Dealers /><Privacy /><About /></>)}
            {status === 'loading' && [0, 1, 2].map((i) => <div key={i} className="skeleton h-48" />)}
            {status === 'error' && (
              <div className="bg-surface border border-hairline rounded-2xl ambient-card p-5">
                <p className="text-error text-label-md">{loadError}</p>
                <button type="button" onClick={() => useSettings.getState().load()} className="mt-3 min-h-[44px] px-4 rounded-xl bg-tea-100 text-primary font-label-lg text-label-lg">Try again</button>
              </div>
            )}
          </main>
        </div>
      </div>
      {status === 'ready' && <SaveBar />}
    </AppShell>
  )
}
