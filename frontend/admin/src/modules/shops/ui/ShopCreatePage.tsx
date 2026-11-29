import { useNavigate } from 'react-router'
import { useTranslation } from 'react-i18next'
import { PageHeader } from '../../../components/ui/PageHeader'
import { useCreateShop } from '../hooks/useShops'
import { emptyShopForm } from '../shopForm'
import { ShopForm } from './ShopForm'

export function ShopCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const createShop = useCreateShop()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.shops'), to: '/shops' }, { label: t('shops.new') }]}
        title={t('shops.new')}
        description={t('shops.newText')}
      />
      <ShopForm
        initialValues={emptyShopForm}
        submitLabel={t('shops.create')}
        isSaving={createShop.isPending}
        error={createShop.error}
        onSubmit={(values) => createShop.mutate(values, { onSuccess: () => navigate('/shops') })}
      />
    </div>
  )
}
