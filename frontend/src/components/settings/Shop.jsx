import Panel, { INPUT, LABEL } from './Panel'
import { useSettings } from '../../store/settings'
import { useAuth } from '../../store/auth'

export default function Shop() {
  const shop = useSettings((s) => s.draft.shop), owner = useSettings((s) => s.draft.owner), edit = useSettings((s) => s.edit)
  const phone = useAuth((s) => s.me?.phone)
  return (
    <Panel id="sec-shop" headingId="h-shop" icon="storefront" title="Shop & profile" subtitle="How your shop appears on bills and voice greetings.">
      <div className="grid gap-4 sm:grid-cols-2">
        <div><label className={LABEL} htmlFor="shop">Shop name</label>
          <input type="text" id="shop" maxLength={80} autoComplete="off" className={INPUT} value={shop} onChange={(e) => edit('shop', e.target.value)} /></div>
        <div><label className={LABEL} htmlFor="owner">Your name</label>
          <input type="text" id="owner" maxLength={60} autoComplete="off" className={INPUT} value={owner} onChange={(e) => edit('owner', e.target.value)} /></div>
        {phone && (
          <div className="sm:col-span-2"><label className={LABEL} htmlFor="phone">Mobile number</label>
            <input type="text" id="phone" readOnly value={phone} className="w-full min-h-[48px] rounded-xl border border-hairline bg-sunken text-ink-600 px-3.5" />
            <p className="text-label-sm text-ink-400 mt-1">Your login ID. It cannot be changed here.</p></div>
        )}
      </div>
    </Panel>
  )
}
