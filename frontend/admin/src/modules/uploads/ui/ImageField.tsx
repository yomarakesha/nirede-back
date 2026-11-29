import type { ChangeEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '../../../components/ui/Button'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import type { UploadedImage } from '../../../types/common'
import { useUploadImage } from '../hooks/useUploadImage'

type ImageFieldProps = {
  label: string
  value: UploadedImage | null
  onChange: (image: UploadedImage | null) => void
}

export function ImageField({ label, value, onChange }: ImageFieldProps) {
  const { t } = useTranslation()
  const upload = useUploadImage()

  function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file) upload.mutate(file, { onSuccess: (image) => onChange(image) })
  }

  return (
    <div>
      <p className="mb-1.5 text-sm font-semibold text-neutral-700">{label}</p>
      <div className="flex items-center gap-4">
        <div className="flex size-20 shrink-0 items-center justify-center overflow-hidden rounded-2xl bg-card ring-1 ring-neutral-200">
          {value ? (
            <img src={value.url} alt="" className="size-full object-cover" />
          ) : (
            <span className="text-xs text-neutral-400">{t('uploads.none')}</span>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <label className={`${buttonStyles({ variant: 'white', size: 'sm' })} cursor-pointer`}>
            {upload.isPending ? t('uploads.uploading') : value ? t('uploads.replace') : t('uploads.upload')}
            <input
              type="file"
              accept="image/*"
              className="sr-only"
              disabled={upload.isPending}
              onChange={handleFile}
            />
          </label>
          {value && (
            <Button variant="danger" size="sm" onClick={() => onChange(null)}>
              {t('uploads.remove')}
            </Button>
          )}
        </div>
      </div>
      {upload.error && (
        <div className="mt-2">
          <ErrorMessage error={upload.error} />
        </div>
      )}
    </div>
  )
}
