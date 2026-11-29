import { useNavigate } from 'react-router'
import { useTranslation } from 'react-i18next'
import { PageHeader } from '../../../components/ui/PageHeader'
import { useCreatePromotion } from '../hooks/usePromotions'
import { emptyPromotionForm } from '../promotionForm'
import { PromotionForm } from './PromotionForm'

export function PromotionCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const createPromotion = useCreatePromotion()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.promotions'), to: '/promotions' }, { label: t('promotions.new') }]}
        title={t('promotions.new')}
        description={t('promotions.newText')}
      />
      <PromotionForm
        initialValues={emptyPromotionForm}
        canChangeShop
        submitLabel={t('promotions.create')}
        isSaving={createPromotion.isPending}
        error={createPromotion.error}
        onSubmit={(values, shopId) =>
          createPromotion.mutate({ ...values, shop_id: shopId }, { onSuccess: () => navigate('/promotions') })
        }
      />
    </div>
  )
}
