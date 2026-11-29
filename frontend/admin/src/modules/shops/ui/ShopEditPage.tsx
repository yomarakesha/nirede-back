import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { useTranslation } from 'react-i18next'
import { StarIcon, TrashIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormSkeleton } from '../../../components/ui/FormLayout'
import { PageHeader } from '../../../components/ui/PageHeader'
import { PremiumBadge } from '../../../components/ui/PremiumBadge'
import { Tabs } from '../../../components/ui/Tabs'
import { confirmAction } from '../../../stores/dialog'
import { useDeleteShop, useShop, useUpdateShop } from '../hooks/useShops'
import { shopToFormValues } from '../shopForm'
import { ShopForm } from './ShopForm'
import { SubscriptionsSection } from './SubscriptionsSection'

type ShopTab = 'main' | 'premium'

export function ShopEditPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const shopId = Number(useParams().id)
  const [tab, setTab] = useState<ShopTab>('main')
  const { data: shop, isPending, error } = useShop(shopId)
  const updateShop = useUpdateShop(shopId)
  const deleteShop = useDeleteShop()

  async function handleDelete() {
    if (!shop) return
    const confirmed = await confirmAction({
      title: t('shops.deleteTitle'),
      message: t('form.deleteForever', { name: shop.name }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deleteShop.mutate(shop.id, { onSuccess: () => navigate('/shops') })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.shops'), to: '/shops' }, { label: shop?.name ?? t('shops.shop') }]}
        title={shop?.name ?? t('shops.shop')}
        description={shop ? `ID ${shop.id}` : undefined}
        meta={
          shop && (
            <>
              {shop.is_premium && <PremiumBadge />}
              <ActiveBadge active={shop.is_active} />
            </>
          )
        }
        actions={
          shop && (
            <Button variant="danger" onClick={handleDelete} loading={deleteShop.isPending}>
              <TrashIcon className="size-4" />
              {t('common.delete')}
            </Button>
          )
        }
      />

      {deleteShop.error && <ErrorMessage error={deleteShop.error} />}
      {isPending && <FormSkeleton />}
      {error && <ErrorMessage error={error} />}

      {shop && (
        <>
          <Tabs
            tabs={[
              { value: 'main', label: t('form.main') },
              {
                value: 'premium',
                label: t('common.premium'),
                extra: shop.is_premium && <StarIcon className="size-3.5 text-gold-400" fill="currentColor" />,
              },
            ]}
            value={tab}
            onChange={setTab}
          />

          <div hidden={tab !== 'main'}>
            <ShopForm
              key={shop.id}
              initialValues={shopToFormValues(shop)}
              submitLabel={t('common.save')}
              isSaving={updateShop.isPending}
              error={updateShop.error}
              onSubmit={(values) => updateShop.mutate(values, { onSuccess: () => navigate('/shops') })}
            />
          </div>
          <div hidden={tab !== 'premium'}>
            <SubscriptionsSection shopId={shop.id} isPremium={shop.is_premium} />
          </div>
        </>
      )}
    </div>
  )
}
