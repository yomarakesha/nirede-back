import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'
import { PageHeader } from '../../../components/ui/PageHeader'
import { emptyCity } from '../cityForm'
import { useCreateCity } from '../hooks/useCities'
import { CityForm } from './CityForm'

export function CityCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const createCity = useCreateCity()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.cities'), to: '/cities' }, { label: t('cities.new') }]}
        title={t('cities.new')}
        description={t('cities.newText')}
      />
      <CityForm
        initialValues={emptyCity}
        submitLabel={t('cities.create')}
        isSaving={createCity.isPending}
        error={createCity.error}
        onSubmit={(values) => createCity.mutate(values, { onSuccess: () => navigate('/cities') })}
      />
    </div>
  )
}
