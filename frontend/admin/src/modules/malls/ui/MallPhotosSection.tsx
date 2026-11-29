import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormActions, FormCard, FormSection, FormSkeleton } from '../../../components/ui/FormLayout'
import type { UploadedImage } from '../../../types/common'
import { PhotosField } from '../../uploads/ui/PhotosField'
import { useMallDetails, useReplaceMallPhotos } from '../hooks/useMalls'

function PhotosForm({ mallId, initialPhotos }: { mallId: number; initialPhotos: UploadedImage[] }) {
  const { t } = useTranslation()
  const [photos, setPhotos] = useState(initialPhotos)
  const replacePhotos = useReplaceMallPhotos(mallId)
  const hasChanges = JSON.stringify(photos) !== JSON.stringify(initialPhotos)

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    replacePhotos.mutate(photos.map((photo) => photo.path))
  }

  return (
    <form onSubmit={handleSubmit}>
      <FormCard>
        <FormSection
          title={t('form.photos')}
          description={t('malls.photosText')}
        >
          <PhotosField label={t('malls.gallery')} value={photos} onChange={setPhotos} />
        </FormSection>
        <FormActions
          cancelTo="/malls"
          submitLabel={t('malls.savePhotos')}
          isSaving={replacePhotos.isPending}
          hasChanges={hasChanges}
          error={replacePhotos.error}
        />
      </FormCard>
    </form>
  )
}

export function MallPhotosSection({ mallId }: { mallId: number }) {
  const { t } = useTranslation()
  const details = useMallDetails(mallId)

  if (details.isPending) return <FormSkeleton />
  if (details.error) {
    return (
      <div className="space-y-2">
        <ErrorMessage error={details.error} />
        <p className="text-sm text-neutral-500">{t('malls.detailsHint')}</p>
      </div>
    )
  }
  return <PhotosForm key={mallId} mallId={mallId} initialPhotos={details.data.photos} />
}
