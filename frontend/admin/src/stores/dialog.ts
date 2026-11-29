import { create } from 'zustand'
import i18n from '../i18n'

export type DialogOptions = {
  title: string
  message?: string
  confirmLabel: string
  danger?: boolean
  askReason?: boolean
}

export type DialogResult = {
  confirmed: boolean
  reason: string
}

type DialogState = {
  id: number
  options: DialogOptions | null
  resolve: ((result: DialogResult) => void) | null
  open: (options: DialogOptions) => Promise<DialogResult>
  close: (result: DialogResult) => void
}

export const useDialogStore = create<DialogState>()((set, get) => ({
  id: 0,
  options: null,
  resolve: null,
  open: (options) =>
    new Promise((resolve) => {
      get().resolve?.({ confirmed: false, reason: '' })
      set({ id: get().id + 1, options, resolve })
    }),
  close: (result) => {
    get().resolve?.(result)
    set({ options: null, resolve: null })
  },
}))

export async function confirmAction(options: Omit<DialogOptions, 'askReason'>) {
  const result = await useDialogStore.getState().open(options)
  return result.confirmed
}

export async function askReason(title: string, message: string) {
  const result = await useDialogStore
    .getState()
    .open({ title, message, confirmLabel: i18n.t('moderation.reject'), danger: true, askReason: true })
  return result.confirmed ? result.reason.trim() : null
}
