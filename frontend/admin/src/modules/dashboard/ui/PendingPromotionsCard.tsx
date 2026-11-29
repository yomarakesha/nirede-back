import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { CheckIcon, CloseIcon, PercentIcon } from '../../../components/icons'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { RowActionButton, RowActions, TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { formatDate } from '../../../lib/format'
import { askRejectReason } from '../../../lib/moderation'
import type { Promotion } from '../../../types/promotion'
import { useApprovePromotion, useRejectPromotion } from '../../promotions/hooks/usePromotions'
import { PromotionThumb } from '../../promotions/ui/PromotionThumb'
import { usePendingPromotions } from '../hooks/useDashboard'
import { CardHeader } from './CardHeader'

export function PendingPromotionsCard() {
  const { t } = useTranslation()
  const { data, isPending, error } = usePendingPromotions()
  const approve = useApprovePromotion()
  const reject = useRejectPromotion()
  const isBusy = approve.isPending || reject.isPending
  const actionError = approve.error ?? reject.error

  async function handleReject(promotion: Promotion) {
    const comment = await askRejectReason()
    if (comment) reject.mutate({ id: promotion.id, comment })
  }

  return (
    <TableCard
      toolbar={<CardHeader
          title={t('dashboard.pendingPromotions')}
          count={data?.total}
          linkTo="/promotions"
          linkLabel={t('dashboard.allPromotions')}
        />}
    >
      {actionError && (
        <div className="px-6 pt-4">
          <ErrorMessage error={actionError} />
        </div>
      )}
      {isPending && <TableSkeleton rows={3} />}
      {error && <TableError error={error} />}
      {data && data.items.length === 0 && (
        <TableEmpty
          icon={PercentIcon}
          title={t('dashboard.noPromotions')}
          description={t('dashboard.noPromotionsText')}
        />
      )}

      {data && data.items.length > 0 && (
        <ul className="divide-y divide-neutral-100">
          {data.items.map((promotion) => (
            <li key={promotion.id} className="flex items-center gap-3 px-6 py-3.5 transition-colors hover:bg-surface/50">
              <PromotionThumb promotion={promotion} />
              <div className="min-w-0 flex-1">
                <Link
                  to={`/promotions/${promotion.id}`}
                  className="block truncate font-semibold text-neutral-900 hover:text-brand-700 dark:hover:text-brand-300"
                >
                  {promotion.title_ru}
                </Link>
                <p className="truncate text-xs text-neutral-500">
                  {promotion.shop.name} · {formatDate(promotion.starts_at)} — {formatDate(promotion.ends_at)}
                </p>
              </div>
              <RowActions editTo={`/promotions/${promotion.id}`}>
                <RowActionButton
                  label={t('moderation.approve')}
                  icon={CheckIcon}
                  tone="success"
                  disabled={isBusy}
                  onClick={() => approve.mutate(promotion.id)}
                />
                <RowActionButton
                  label={t('moderation.reject')}
                  icon={CloseIcon}
                  tone="danger"
                  disabled={isBusy}
                  onClick={() => handleReject(promotion)}
                />
              </RowActions>
            </li>
          ))}
        </ul>
      )}
    </TableCard>
  )
}
