import { useToast } from '../store/toast'

export default function Toast() {
  const { message, isError, visible } = useToast()
  return (
    <div role="status" aria-live="polite"
      className={`fixed left-1/2 bottom-24 md:bottom-8 z-[90] -translate-x-1/2 max-w-[92vw] rounded-full px-[18px] py-[11px] text-[14px] font-medium text-white float-shadow pointer-events-none transition-all duration-200 ${isError ? 'bg-error' : 'bg-ink-900'} ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'}`}>
      {message}
    </div>
  )
}
