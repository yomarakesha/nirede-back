import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'
import { PageHeader } from '../../../components/ui/PageHeader'
import { useCreateMall } from '../hooks/useMalls'
import { emptyMallForm } from '../mallForm'
import { MallForm } from './MallForm'

export function MallCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const createMall = useCreateMall()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.malls'), to: '/malls' }, { label: t('malls.new') }]}
        title={t('malls.newTitle')}
        description={t('malls.newText')}
      />
      <MallForm
        initialValues={emptyMallForm}
        submitLabel={t('malls.create')}
        isSaving={createMall.isPending}
        error={createMall.error}
        onSubmit={(values) => createMall.mutate(values, { onSuccess: () => navigate('/malls') })}
      />
    </div>
  )
}
