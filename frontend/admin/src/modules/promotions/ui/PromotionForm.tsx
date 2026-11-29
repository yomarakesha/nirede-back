import { useState, type SubmitEvent } from 'react'
import { z } from 'zod'
import { useTranslation } from 'react-i18next'
import { Field } from '../../../components/ui/Field'
import { inputStyles, textareaStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection } from '../../../components/ui/FormLayout'
import { SearchSelect } from '../../../components/ui/SearchSelect'
import { useUnsavedChangesWarning } from '../../../hooks/useUnsavedChangesWarning'
import type { PromotionInput } from '../../../types/promotion'
import { useShopOptions } from '../../shops/hooks/useShops'
import { ImageField } from '../../uploads/ui/ImageField'
import { formValuesToPromotionInput, promotionSchema, type PromotionFormValues } from '../promotionForm'

type PromotionFormProps = {
  initialValues: PromotionFormValues
  canChangeShop: boolean
  submitLabel: string
  isSaving: boolean
  error: Error | null
  onSubmit: (values: PromotionInput, shopId: number) => void
}

export function PromotionForm({ initialValues, canChangeShop, submitLabel, isSaving, error, onSubmit }: PromotionFormProps) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState<Record<string, string[] | undefined>>({})
  const shops = useShopOptions()
  const shopOptions = shops.data?.items.map((shop) => ({ value: String(shop.id), label: shop.name })) ?? []

  const hasChanges = JSON.stringify(values) !== JSON.stringify(initialValues)
  useUnsavedChangesWarning(hasChanges && !isSaving)

  function change<Key extends keyof PromotionFormValues>(key: Key, value: PromotionFormValues[Key]) {
    setValues({ ...values, [key]: value })
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = promotionSchema.safeParse(values)
    if (!result.success) {
      setErrors(z.flattenError(result.error).fieldErrors)
      return
    }

    setErrors({})
    onSubmit(formValuesToPromotionInput(values), Number(values.shop_id))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection
          title={t('shops.shop')}
          description={
            canChangeShop
              ? t('promotions.shopTextNew')
              : t('promotions.shopTextExisting')
          }
        >
          <Field label={t('shops.shop')} error={errors.shop_id?.[0]}>
            <SearchSelect
              options={shopOptions}
              value={values.shop_id}
              disabled={!canChangeShop}
              onChange={(shopId) => change('shop_id', shopId)}
              placeholder={shops.isPending ? t('common.loading') : t('promotions.findShop')}
            />
          </Field>
        </FormSection>

        <FormSection title={t('promotions.text')} description={t('promotions.textText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('promotions.titleRu')} error={errors.title_ru?.[0]}>
              <input
                value={values.title_ru}
                onChange={(e) => change('title_ru', e.target.value)}
                placeholder="−30% на пальто и пуховики"
                className={inputStyles}
              />
            </Field>
            <Field label={t('promotions.titleTk')} error={errors.title_tk?.[0]}>
              <input value={values.title_tk} onChange={(e) => change('title_tk', e.target.value)} className={inputStyles} />
            </Field>
          </div>
          <div className="sm:max-w-56">
            <Field label={t('promotions.badge')} error={errors.badge?.[0]} hint={t('promotions.badgeHint')}>
              <input
                value={values.badge}
                onChange={(e) => change('badge', e.target.value)}
                placeholder="−30%"
                className={inputStyles}
              />
            </Field>
          </div>
          <Field label={t('promotions.descriptionRu')} hint={t('form.optional')}>
            <textarea
              value={values.description_ru}
              onChange={(e) => change('description_ru', e.target.value)}
              className={textareaStyles}
            />
          </Field>
          <Field label={t('promotions.descriptionTk')} hint={t('form.optional')}>
            <textarea
              value={values.description_tk}
              onChange={(e) => change('description_tk', e.target.value)}
              className={textareaStyles}
            />
          </Field>
        </FormSection>

        <FormSection title={t('promotions.dates')} description={t('promotions.datesText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('promotions.start')} error={errors.starts_on?.[0]}>
              <input
                type="date"
                value={values.starts_on}
                onChange={(e) => change('starts_on', e.target.value)}
                className={inputStyles}
              />
            </Field>
            <Field label={t('promotions.end')} error={errors.ends_on?.[0]}>
              <input
                type="date"
                value={values.ends_on}
                onChange={(e) => change('ends_on', e.target.value)}
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection title={t('promotions.image')} description={t('promotions.imageText')}>
          <ImageField label={t('promotions.file')} value={values.image} onChange={(image) => change('image', image)} />
        </FormSection>

        <FormActions
          cancelTo="/promotions"
          submitLabel={submitLabel}
          isSaving={isSaving}
          hasChanges={hasChanges}
          error={error}
        />
      </FormCard>
    </form>
  )
}
