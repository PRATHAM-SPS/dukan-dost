import { useEffect } from 'react'
import { useSettings, hasChanges } from '../store/settings'

/** Browser "leave site?" prompt while the Settings draft differs from what is saved. */
export function useUnsavedWarning() {
  useEffect(() => {
    const h = (e) => { if (hasChanges(useSettings.getState())) { e.preventDefault(); e.returnValue = '' } }
    addEventListener('beforeunload', h)
    return () => removeEventListener('beforeunload', h)
  }, [])
}
