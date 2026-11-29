import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { StarIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { Field } from '../../../components/ui/Field'
import { inputStyles } from '../../../components/ui/fieldStyles'
import { FormCard, FormSection } from '../../../components/ui/FormLayout'
import { emptyToNull } from '../../../lib/form'
import { formatDate } from '../../../lib/format'
import { useCreateSubscription, useShopSubscriptions } from '../hooks/useShops'

type SubscriptionsSectionProps = {
  shopId: number
  isPremium: boolean
}

export function SubscriptionsSection({ shopId, isPremium }: SubscriptionsSectionProps) {
  const { t } = useTranslation()
  const subscriptions = useShopSubscriptions(shopId)
  const createSubscription = useCreateSubscription(shopId)
  const [amount, setAmount] = useState('30')
  const [days, setDays] = useState('30')
  const [note, setNote] = useState('')

  const latest = subscriptions.data?.at(-1)

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    createSubscription.mutate(
      { amount: Number(amount) || 0, days: Number(days) || 30, note: emptyToNull(note) },
      { onSuccess: () => setNote('') },
    )
  }

  return (
    <FormCard>
      <FormSection
        title={t('table.status')}
        description={t('shops.premium.statusText')}
      >
        <div
          className={
            isPremium
              ? 'flex items-center gap-4 rounded-2xl bg-gold-50 p-4 ring-1 ring-gold-300/70 ring-inset dark:ring-gold-400/30'
              : 'flex items-center gap-4 rounded-2xl bg-surface p-4'
          }
        >
          <span
            className={
              isPremium
                ? 'flex size-11 shrink-0 items-center justify-center rounded-2xl bg-gold-400 text-gold-900'
                : 'flex size-11 shrink-0 items-center justify-center rounded-2xl bg-card text-neutral-400'
            }
          >
            <StarIcon className="size-5" fill={isPremium ? 'currentColor' : 'none'} />
          </span>
          <div>
            <p className="font-bold text-neutral-900">{isPremium ? t('shops.premium.active') : t('shops.premium.inactive')}</p>
            <p className="text-sm text-neutral-600">
              {latest
                ? t('shops.premium.lastSubscription', { from: formatDate(latest.starts_at), to: formatDate(latest.ends_at) })
                : t('shops.premium.noSubscriptions')}
            </p>
          </div>
        </div>
      </FormSection>

      <FormSection title={t('shops.premium.history')} description={t('shops.premium.historyText')}>
        {subscriptions.isPending && <p className="text-sm text-neutral-500">{t('common.loading')}</p>}
        {subscriptions.error && <ErrorMessage error={subscriptions.error} />}
        {subscriptions.data && subscriptions.data.length === 0 && (
          <p className="rounded-2xl bg-surface px-4 py-6 text-center text-sm text-neutral-500">{t('shops.premium.emptyHistory')}</p>
        )}
        {subscriptions.data && subscriptions.data.length > 0 && (
          <ul className="divide-y divide-neutral-100 rounded-2xl ring-1 ring-neutral-200/70">
            {subscriptions.data.map((subscription) => (
              <li key={subscription.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm">
                <span className="font-semibold text-neutral-900">
                  {formatDate(subscription.starts_at)} — {formatDate(subscription.ends_at)}
                </span>
                <span className="text-neutral-600">
                  {Number(subscription.amount)} TMT{subscription.note ? ` · ${subscription.note}` : ''}
                </span>
              </li>
            ))}
          </ul>
        )}
      </FormSection>

      <FormSection title={t('shops.premium.extend')} description={t('shops.premium.extendText')}>
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-3">
            <Field label={t('shops.premium.amount')}>
              <input type="number" min={0} value={amount} onChange={(e) => setAmount(e.target.value)} className={inputStyles} />
            </Field>
            <Field label={t('shops.premium.days')} hint={t('shops.premium.daysHint')}>
              <input
                type="number"
                min={1}
                max={366}
                value={days}
                onChange={(e) => setDays(e.target.value)}
                className={inputStyles}
              />
            </Field>
            <Field label={t('shops.premium.note')} hint={t('form.optional')}>
              <input
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder={t('shops.premium.notePlaceholder')}
                className={inputStyles}
              />
            </Field>
          </div>
          {createSubscription.error && <ErrorMessage error={createSubscription.error} />}
          <Button type="submit" loading={createSubscription.isPending}>
            <StarIcon className="size-4" />
            {t('shops.premium.addSubscription')}
          </Button>
        </form>
      </FormSection>
    </FormCard>
  )
}
