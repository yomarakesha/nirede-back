import type { ChangeEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { CloseIcon, PlusIcon } from '../../../components/icons'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import type { UploadedImage } from '../../../types/common'
import { isVideoPath } from '../api/uploadsApi'
import { useUploadImage, useUploadMedia } from '../hooks/useUploadImage'

type PhotosFieldProps = {
  label: string
  value: UploadedImage[]
  onChange: (photos: UploadedImage[]) => void
  /** Also accept MP4 / WebM / MOV videos (shop gallery). */
  allowVideo?: boolean
}

export function PhotosField({ label, value, onChange, allowVideo = false }: PhotosFieldProps) {
  const { t } = useTranslation()
  const imageUpload = useUploadImage()
  const mediaUpload = useUploadMedia()
  const upload = allowVideo ? mediaUpload : imageUpload

  async function handleFiles(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    event.target.value = ''

    const uploaded: UploadedImage[] = []
    for (const file of files) {
      try {
        uploaded.push(await upload.mutateAsync(file))
      } catch {
        break
      }
    }
    if (uploaded.length > 0) onChange([...value, ...uploaded])
  }

  function removePhoto(path: string) {
    onChange(value.filter((photo) => photo.path !== path))
  }

  return (
    <div>
      <p className="mb-1.5 text-sm font-semibold text-neutral-700">{label}</p>
      <div className="flex flex-wrap gap-3">
        {value.map((photo) => (
          <div key={photo.path} className="relative size-24 overflow-hidden rounded-2xl bg-card ring-1 ring-neutral-200">
            {isVideoPath(photo.path) ? (
              <video src={photo.url} muted playsInline preload="metadata" className="size-full object-cover" />
            ) : (
              <img src={photo.url} alt="" className="size-full object-cover" />
            )}
            <button
              type="button"
              onClick={() => removePhoto(photo.path)}
              className="absolute top-1.5 right-1.5 flex size-7 items-center justify-center rounded-full bg-card/90 text-neutral-700 hover:bg-card"
              aria-label={t('uploads.removePhoto')}
            >
              <CloseIcon className="size-4" />
            </button>
          </div>
        ))}

        <label className="flex size-24 cursor-pointer flex-col items-center justify-center gap-1 rounded-2xl bg-card text-xs font-semibold text-brand-700 dark:text-brand-300 ring-1 ring-neutral-200 hover:bg-brand-50">
          <PlusIcon className="size-5" />
          {upload.isPending ? t('uploads.uploading') : t('uploads.add')}
          <input
            type="file"
            accept={allowVideo ? 'image/*,video/mp4,video/webm,video/quicktime' : 'image/*'}
            multiple
            className="sr-only"
            disabled={upload.isPending}
            onChange={handleFiles}
          />
        </label>
      </div>
      {upload.error && (
        <div className="mt-2">
          <ErrorMessage error={upload.error} />
        </div>
      )}
    </div>
  )
}
