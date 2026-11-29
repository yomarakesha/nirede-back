import { create } from 'zustand'

type Toast = {
  id: number
  message: string
}

type ToastState = {
  toasts: Toast[]
  show: (message: string) => void
  dismiss: (id: number) => void
}

let nextId = 1

export const useToastStore = create<ToastState>()((set, get) => ({
  toasts: [],
  show: (message) => {
    const id = nextId++
    set({ toasts: [...get().toasts, { id, message }] })
    setTimeout(() => get().dismiss(id), 3000)
  },
  dismiss: (id) => set({ toasts: get().toasts.filter((toast) => toast.id !== id) }),
}))

export function showToast(message: string) {
  useToastStore.getState().show(message)
}
