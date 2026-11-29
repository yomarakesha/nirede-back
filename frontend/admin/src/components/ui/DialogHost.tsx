import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useDialogStore, type DialogOptions, type DialogResult } from '../../stores/dialog'
import { Button } from './Button'
import { textareaStyles } from './fieldStyles'

type DialogContentProps = {
  options: DialogOptions
  onClose: (result: DialogResult) => void
}

function DialogContent({ options, onClose }: DialogContentProps) {
  const { t } = useTranslation()
  const titleId = useId()
  const [reason, setReason] = useState('')
  const canConfirm = !options.askReason || reason.trim().length > 0

  function cancel() {
    onClose({ confirmed: false, reason: '' })
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onKeyDown={(event) => {
        if (event.key === 'Escape') cancel()
      }}
    >
      <div className="absolute inset-0 bg-brand-900/40 dark:bg-black/60" onClick={cancel} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="relative w-full max-w-md space-y-4 rounded-3xl bg-card p-6 shadow-xl dark:ring-1 dark:ring-white/10"
      >
        <h2 id={titleId} className="text-lg font-bold text-neutral-900">
          {options.title}
        </h2>
        {options.message && <p className="text-sm text-neutral-600">{options.message}</p>}

        {options.askReason && (
          <textarea
            autoFocus
            value={reason}
            maxLength={1000}
            onChange={(event) => setReason(event.target.value)}
            placeholder={t('moderation.reasonPlaceholder')}
            className={textareaStyles}
          />
        )}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={cancel}>
            {t('common.cancel')}
          </Button>
          <Button
            autoFocus={!options.askReason}
            variant={options.danger ? 'destructive' : 'primary'}
            disabled={!canConfirm}
            onClick={() => onClose({ confirmed: true, reason })}
          >
            {options.confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}

export function DialogHost() {
  const id = useDialogStore((state) => state.id)
  const options = useDialogStore((state) => state.options)
  const close = useDialogStore((state) => state.close)

  if (!options) return null
  return <DialogContent key={id} options={options} onClose={close} />
}
