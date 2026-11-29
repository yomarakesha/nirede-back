import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router'
import { TrashIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormSkeleton } from '../../../components/ui/FormLayout'
import { PageHeader } from '../../../components/ui/PageHeader'
import { confirmAction } from '../../../stores/dialog'
import { useCity, useDeleteCity, useUpdateCity } from '../hooks/useCities'
import { CityForm } from './CityForm'

export function CityEditPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const cityId = Number(useParams().id)
  const { data: city, isPending, error } = useCity(cityId)
  const updateCity = useUpdateCity(cityId)
  const deleteCity = useDeleteCity()

  async function handleDelete() {
    if (!city) return
    const confirmed = await confirmAction({
      title: t('cities.deleteTitle'),
      message: t('form.deleteForever', { name: city.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deleteCity.mutate(city.id, { onSuccess: () => navigate('/cities') })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.cities'), to: '/cities' }, { label: city?.name_ru ?? t('cities.city') }]}
        title={city?.name_ru ?? t('cities.city')}
        description={city ? `ID ${city.id} · ${city.name_tk}` : undefined}
        meta={city && <ActiveBadge active={city.is_active} />}
        actions={
          city && (
            <Button variant="danger" onClick={handleDelete} loading={deleteCity.isPending}>
              <TrashIcon className="size-4" />
              {t('common.delete')}
            </Button>
          )
        }
      />

      {deleteCity.error && <ErrorMessage error={deleteCity.error} />}
      {isPending && <FormSkeleton />}
      {error && <ErrorMessage error={error} />}

      {city && (
        <CityForm
          key={city.id}
          initialValues={{ name_ru: city.name_ru, name_tk: city.name_tk, is_active: city.is_active }}
          submitLabel={t('common.save')}
          isSaving={updateCity.isPending}
          error={updateCity.error}
          onSubmit={(values) => updateCity.mutate(values, { onSuccess: () => navigate('/cities') })}
        />
      )}
    </div>
  )
}
