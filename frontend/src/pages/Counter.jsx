import { useEffect } from 'react'
import AppShell from '../components/AppShell'
import CameraSection from '../components/counter/CameraSection'
import SummaryTiles from '../components/counter/SummaryTiles'
import CustomerCard from '../components/counter/CustomerCard'
import DealerCallCard from '../components/counter/DealerCallCard'
import Conversation from '../components/counter/Conversation'
import ForgetDialog from '../components/counter/ForgetDialog'
import { counterActions, registerBotAudio } from '../store/counter'
import '../components/counter/counter.css'

export default function Counter() {
  useEffect(() => {
    counterActions.init()
    return () => counterActions.dispose()
  }, [])
  return (
    <AppShell>
      <div className="cnt-root">
        <main className="max-w-6xl mx-auto px-margin md:px-margin-desktop pt-4 md:pt-6 grid gap-space-md md:grid-cols-2 md:gap-6 md:items-start">
          <div className="space-y-space-md min-w-0">
            <CameraSection />
            <SummaryTiles />
          </div>
          <div className="space-y-space-md min-w-0">
            <CustomerCard />
            <DealerCallCard />
            <Conversation />
          </div>
        </main>
        <ForgetDialog />
        <audio ref={registerBotAudio} autoPlay />
      </div>
    </AppShell>
  )
}
