import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { CheckIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { Field } from '../../../components/ui/Field'
import { inputStyles } from '../../../components/ui/fieldStyles'
import { ToggleField } from '../../../components/ui/ToggleField'
import { emptyToNull } from '../../../lib/form'
import type { SellerApplication } from '../../../types/sellerApplication'
import type { LocationInput, ShopInput } from '../../../types/shop'
import { useApproveSellerApplication } from '../hooks/useSellerApplications'

function applicationToLocation(application: SellerApplication): LocationInput {
  if (application.mall_id) {
    return {
      mall_id: application.mall_id,
      city_id: null,
      floor: application.floor,
      row: application.row,
      number: application.number,
      address_ru: null,
      address_tk: null,
    }
  }

  return {
    mall_id: null,
    city_id: application.city_id,
    floor: null,
    row: null,
    number: null,
    address_ru: application.address,
    address_tk: application.address,
  }
}

function applicationToShop(application: SellerApplication, name: string): ShopInput {
  return {
    name,
    logo: null,
    photos: [],
    tagline_ru: null,
    tagline_tk: null,
    description_ru: null,
    description_tk: null,
    phone: application.contact_phone,
    instagram: null,
    tiktok: null,
    opens_at: null,
    closes_at: null,
    how_to_find_ru: null,
    how_to_find_tk: null,
    category_ids: [],
    is_active: true,
    locations: [applicationToLocation(application)],
  }
}

type ApproveApplicationFormProps = {
  application: SellerApplication
  onCancel: () => void
}

export function ApproveApplicationForm({ application, onCancel }: ApproveApplicationFormProps) {
  const { t } = useTranslation()
  const approve = useApproveSellerApplication()
  const needsShop = application.shop_id === null
  const [shopName, setShopName] = useState(application.shop_name)
  const [withPremium, setWithPremium] = useState(true)
  const [amount, setAmount] = useState('30')
  const [days, setDays] = useState('30')
  const [note, setNote] = useState('')

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    approve.mutate(
      {
        id: application.id,
        data: {
          shop: needsShop ? applicationToShop(application, shopName.trim()) : null,
          subscription: withPremium
            ? { amount: Number(amount) || 0, days: Number(days) || 30, note: emptyToNull(note) }
            : null,
        },
      },
      { onSuccess: onCancel },
    )
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4 rounded-2xl bg-surface p-4 sm:p-5">
      <p className="text-sm font-bold text-neutral-900">{t('sellerApplications.approveTitle')}</p>

      {needsShop ? (
        <Field label={t('sellerApplications.newShop')} hint={t('sellerApplications.newShopHint')}>
          <input value={shopName} onChange={(e) => setShopName(e.target.value)} className={inputStyles} />
        </Field>
      ) : (
        <p className="text-sm text-neutral-600">{t('sellerApplications.existingShop', { id: application.shop_id })}</p>
      )}

      <ToggleField
        label={t('sellerApplications.enablePremium')}
        description={t('sellerApplications.enablePremiumText')}
        checked={withPremium}
        onChange={setWithPremium}
        tone="white"
      />

      {withPremium && (
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label={t('shops.premium.amount')}>
            <input type="number" min={0} value={amount} onChange={(e) => setAmount(e.target.value)} className={inputStyles} />
          </Field>
          <Field label={t('shops.premium.days')}>
            <input
              type="number"
              min={1}
              max={366}
              value={days}
              onChange={(e) => setDays(e.target.value)}
              className={inputStyles}
            />
          </Field>
          <Field label={t('shops.premium.note')}>
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder={t('sellerApplications.notePlaceholder')}
              className={inputStyles}
            />
          </Field>
        </div>
      )}

      {approve.error && <ErrorMessage error={approve.error} />}

      <div className="flex gap-2">
        <Button type="submit" loading={approve.isPending} disabled={needsShop && !shopName.trim()}>
          <CheckIcon className="size-4" />
          {t('sellerApplications.approveSubmit')}
        </Button>
        <Button variant="white" onClick={onCancel}>
          {t('common.cancel')}
        </Button>
      </div>
    </form>
  )
}
