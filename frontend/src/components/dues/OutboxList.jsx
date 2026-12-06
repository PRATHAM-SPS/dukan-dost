import Icon from '../Icon'
import { useDues } from '../../store/dues'

export default function OutboxList({ outbox, loading }) {
  const sendOutbox = useDues((s) => s.sendOutbox)
  return (
    <section aria-labelledby="outHead">
      <h2 id="outHead" className="font-title-sm text-title-sm mb-3">WhatsApp messages</h2>
      <div className="bg-surface border border-hairline rounded-xl ambient-card divide-y divide-hairline overflow-hidden" aria-live="polite">
        {loading ? <div className="p-4"><div className="skeleton h-10" /></div>
          : outbox.length === 0 ? <p className="p-4 text-ink-600 font-body-md text-body-md">No messages yet. Approved reminders and orders appear here: tap Send on WhatsApp, then Send in WhatsApp.</p>
          : outbox.map((o) => {
            const sent = o.status === 'sent'
            return (
              <div key={o.id} className="px-4 py-3 flex items-center gap-3 min-h-[56px]">
                <div className="w-9 h-9 rounded-full bg-tea-100 text-primary flex items-center justify-center shrink-0"><Icon name="chat" className="text-[16px]" /></div>
                <div className="flex-1 min-w-0">
                  <div className="font-label-lg text-label-lg truncate">{`To ${o.to}`}</div>
                  <div className="font-label-sm text-label-sm text-ink-600 truncate">{o.message}</div>
                  <div className="font-label-sm text-label-sm text-ink-400">{o.date}</div>
                </div>
                <button type="button" aria-label={`${sent ? 'Send again' : 'Send'} to ${o.to} on WhatsApp`} onClick={() => sendOutbox(o)}
                  className={'min-h-[44px] px-3 rounded-xl font-label-md text-label-md shrink-0 inline-flex items-center gap-1 ' + (sent ? 'bg-sunken text-ink-600' : 'bg-primary-container text-on-primary')}>
                  <Icon name={sent ? 'done_all' : 'send'} className="text-[16px]" />{sent ? 'Sent · again' : 'Send on WhatsApp'}
                </button>
              </div>
            )
          })}
      </div>
    </section>
  )
}
