import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router'
import { CheckIcon, CloseIcon, TrashIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormSkeleton } from '../../../components/ui/FormLayout'
import { PageHeader } from '../../../components/ui/PageHeader'
import { StatusBadge } from '../../../components/ui/StatusBadge'
import { askRejectReason } from '../../../lib/moderation'
import { confirmAction } from '../../../stores/dialog'
import {
  useApprovePromotion,
  useDeletePromotion,
  usePromotion,
  useRejectPromotion,
  useUpdatePromotion,
} from '../hooks/usePromotions'
import { promotionToFormValues } from '../promotionForm'
import { PromotionForm } from './PromotionForm'

export function PromotionEditPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const promotionId = Number(useParams().id)
  const { data: promotion, isPending, error } = usePromotion(promotionId)
  const updatePromotion = useUpdatePromotion(promotionId)
  const approve = useApprovePromotion()
  const reject = useRejectPromotion()
  const deletePromotion = useDeletePromotion()

  const actionError = approve.error ?? reject.error ?? deletePromotion.error
  const isBusy = approve.isPending || reject.isPending || deletePromotion.isPending

  async function handleReject() {
    const comment = await askRejectReason()
    if (comment) reject.mutate({ id: promotionId, comment })
  }

  async function handleDelete() {
    if (!promotion) return
    const confirmed = await confirmAction({
      title: t('promotions.deleteTitle'),
      message: t('form.deleteForever', { name: promotion.title_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deletePromotion.mutate(promotion.id, { onSuccess: () => navigate('/promotions') })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.promotions'), to: '/promotions' }, { label: promotion?.title_ru ?? t('promotions.promotion') }]}
        title={promotion?.title_ru ?? t('promotions.promotion')}
        description={promotion ? t('promotions.subtitle', { shop: promotion.shop.name, badge: promotion.badge }) : undefined}
        meta={promotion && <StatusBadge status={promotion.status} />}
        actions={
          promotion && (
            <>
              {promotion.status !== 'approved' && (
                <Button onClick={() => approve.mutate(promotion.id)} disabled={isBusy}>
                  <CheckIcon className="size-4" />
                  {t('moderation.approve')}
                </Button>
              )}
              {promotion.status !== 'rejected' && (
                <Button variant="secondary" onClick={handleReject} disabled={isBusy}>
                  <CloseIcon className="size-4" />
                  {t('moderation.reject')}
                </Button>
              )}
              <Button variant="danger" onClick={handleDelete} disabled={isBusy}>
                <TrashIcon className="size-4" />
                {t('common.delete')}
              </Button>
            </>
          )
        }
      />

      {actionError && <ErrorMessage error={actionError} />}
      {promotion?.status === 'rejected' && promotion.admin_comment && (
        <div className="rounded-2xl bg-rose-50 px-5 py-4 text-sm">
          <p className="font-semibold text-rose-700 dark:text-rose-300">{t('moderation.rejectTitle')}</p>
          <p className="mt-1 text-rose-700/90 dark:text-rose-300/90">{promotion.admin_comment}</p>
        </div>
      )}
      {isPending && <FormSkeleton />}
      {error && <ErrorMessage error={error} />}

      {promotion && (
        <PromotionForm
          key={promotion.id}
          initialValues={promotionToFormValues(promotion)}
          canChangeShop={false}
          submitLabel={t('common.save')}
          isSaving={updatePromotion.isPending}
          error={updatePromotion.error}
          onSubmit={(values) => updatePromotion.mutate(values, { onSuccess: () => navigate('/promotions') })}
        />
      )}
    </div>
  )
}
