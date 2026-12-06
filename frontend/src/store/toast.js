import { create } from 'zustand'

let timer
/** Global toast: toast('Saved') from anywhere, <Toast /> renders it. */
export const useToast = create((set) => ({
  message: '', isError: false, visible: false,
  show: (message, isError = false) => {
    set({ message, isError, visible: true })
    clearTimeout(timer); timer = setTimeout(() => set({ visible: false }), 3200)
  },
}))
export const toast = (m, isErr) => useToast.getState().show(m, isErr)
