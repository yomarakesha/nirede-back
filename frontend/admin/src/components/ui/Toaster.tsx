import { useTranslation } from 'react-i18next'
import { useToastStore } from '../../stores/toast'
import { CheckIcon, CloseIcon } from '../icons'

export function Toaster() {
  const { t } = useTranslation()
  const toasts = useToastStore((state) => state.toasts)
  const dismiss = useToastStore((state) => state.dismiss)

  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4 sm:items-end sm:px-6"
    >
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="pointer-events-auto flex items-center gap-3 rounded-2xl bg-brand-900 py-3 pr-3 pl-4 text-sm font-medium text-white shadow-lg dark:ring-1 dark:ring-white/10"
        >
          <CheckIcon className="size-4 shrink-0 text-brand-300" />
          {toast.message}
          <button
            type="button"
            onClick={() => dismiss(toast.id)}
            className="rounded-full p-1 text-white/60 hover:bg-white/10 hover:text-white"
            aria-label={t('common.close')}
          >
            <CloseIcon className="size-4" />
          </button>
        </div>
      ))}
    </div>
  )
}
