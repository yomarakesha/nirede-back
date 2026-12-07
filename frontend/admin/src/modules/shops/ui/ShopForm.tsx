import { useState, type SubmitEvent } from 'react'
import { z } from 'zod'
import { useTranslation } from 'react-i18next'
import { CheckIcon, SearchIcon } from '../../../components/icons'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { Field } from '../../../components/ui/Field'
import { inputStyles, textareaStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection } from '../../../components/ui/FormLayout'
import { ToggleField } from '../../../components/ui/ToggleField'
import { useUnsavedChangesWarning } from '../../../hooks/useUnsavedChangesWarning'
import { cn } from '../../../lib/cn'
import type { ShopInput } from '../../../types/shop'
import { useCategoryOptions } from '../../categories/hooks/useCategories'
import { ImageField } from '../../uploads/ui/ImageField'
import { PhotosField } from '../../uploads/ui/PhotosField'
import { formValuesToShopInput, shopSchema, type ShopFormValues } from '../shopForm'
import { LocationFields } from './LocationFields'

type ShopFormProps = {
  initialValues: ShopFormValues
  submitLabel: string
  isSaving: boolean
  error: Error | null
  onSubmit: (values: ShopInput) => void
}

export function ShopForm({ initialValues, submitLabel, isSaving, error, onSubmit }: ShopFormProps) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState<Record<string, string[] | undefined>>({})
  const [categorySearch, setCategorySearch] = useState('')
  const categories = useCategoryOptions()

  const hasChanges = JSON.stringify(values) !== JSON.stringify(initialValues)
  useUnsavedChangesWarning(hasChanges && !isSaving)

  function change<Key extends keyof ShopFormValues>(key: Key, value: ShopFormValues[Key]) {
    setValues({ ...values, [key]: value })
  }

  function toggleCategory(categoryId: number) {
    const selected = values.category_ids.includes(categoryId)
    change(
      'category_ids',
      selected ? values.category_ids.filter((id) => id !== categoryId) : [...values.category_ids, categoryId],
    )
  }

  function getCategoryLabel(categoryId: number) {
    const category = categories.data?.items.find((item) => item.id === categoryId)
    const parent = categories.data?.items.find((item) => item.id === category?.parent_id)
    return parent ? `${parent.name_ru} / ${category?.name_ru}` : (category?.name_ru ?? '')
  }

  const visibleCategories =
    categories.data?.items.filter((category) =>
      getCategoryLabel(category.id).toLowerCase().includes(categorySearch.trim().toLowerCase()),
    ) ?? []

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = shopSchema.safeParse(values)
    if (!result.success) {
      setErrors(z.flattenError(result.error).fieldErrors)
      return
    }

    setErrors({})
    onSubmit(formValuesToShopInput(values))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection title={t('form.main')} description={t('shops.mainText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('form.name')} error={errors.name?.[0]}>
              <input
                value={values.name}
                onChange={(e) => change('name', e.target.value)}
                placeholder="Moda Line"
                className={inputStyles}
              />
            </Field>
            <Field label={t('form.phone')} error={errors.phone?.[0]}>
              <input
                type="tel"
                value={values.phone}
                onChange={(e) => change('phone', e.target.value)}
                placeholder="+99365100001"
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection title={t('shops.about')} description={t('shops.aboutText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('shops.taglineRu')} error={errors.tagline_ru?.[0]}>
              <input
                value={values.tagline_ru}
                onChange={(e) => change('tagline_ru', e.target.value)}
                placeholder="Женская одежда"
                className={inputStyles}
              />
            </Field>
            <Field label={t('shops.taglineTk')} error={errors.tagline_tk?.[0]}>
              <input
                value={values.tagline_tk}
                onChange={(e) => change('tagline_tk', e.target.value)}
                placeholder="Aýal eşikleri"
                className={inputStyles}
              />
            </Field>
          </div>
          <Field label={t('promotions.descriptionRu')} error={errors.description_ru?.[0]}>
            <textarea
              value={values.description_ru}
              onChange={(e) => change('description_ru', e.target.value)}
              placeholder="Женская одежда из Турции и Италии: пальто, платья и деловые костюмы."
              className={textareaStyles}
            />
          </Field>
          <Field label={t('promotions.descriptionTk')} error={errors.description_tk?.[0]}>
            <textarea
              value={values.description_tk}
              onChange={(e) => change('description_tk', e.target.value)}
              className={textareaStyles}
            />
          </Field>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('shops.instagram')} error={errors.instagram?.[0]} hint={t('shops.handleHint')}>
              <input
                value={values.instagram}
                onChange={(e) => change('instagram', e.target.value)}
                placeholder="@elegance.ashgabat"
                className={inputStyles}
              />
            </Field>
            <Field label={t('shops.tiktok')} error={errors.tiktok?.[0]} hint={t('shops.handleHint')}>
              <input
                value={values.tiktok}
                onChange={(e) => change('tiktok', e.target.value)}
                placeholder="@elegance.tm"
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection
          title={t('shops.logoPhotos')}
          description={t('shops.logoPhotosText')}
        >
          <ImageField label={t('shops.logo')} value={values.logo} onChange={(logo) => change('logo', logo)} />
          <PhotosField
            label={t('shops.shopPhotos')}
            value={values.photos}
            onChange={(photos) => change('photos', photos)}
            allowVideo
          />
        </FormSection>

        <FormSection
          title={t('shops.where')}
          description={t('shops.whereText')}
        >
          <LocationFields locations={values.locations} onChange={(locations) => change('locations', locations)} />
          {errors.locations?.map((message) => (
            <p key={message} className="text-sm font-medium text-rose-600 dark:text-rose-300">
              {message}
            </p>
          ))}
        </FormSection>

        <FormSection title={t('malls.hours')} description={t('malls.hoursText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('malls.opens')}>
              <input
                type="time"
                value={values.opens_at}
                onChange={(e) => change('opens_at', e.target.value)}
                className={inputStyles}
              />
            </Field>
            <Field label={t('malls.closes')}>
              <input
                type="time"
                value={values.closes_at}
                onChange={(e) => change('closes_at', e.target.value)}
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection
          title={t('shops.howToFind')}
          description={t('shops.howToFindText')}
        >
          <Field label={t('common.russian')}>
            <textarea
              value={values.how_to_find_ru}
              onChange={(e) => change('how_to_find_ru', e.target.value)}
              placeholder="От главного входа на эскалаторе на 2 этаж, налево, третий павильон."
              className={textareaStyles}
            />
          </Field>
          <Field label={t('common.turkmen')}>
            <textarea
              value={values.how_to_find_tk}
              onChange={(e) => change('how_to_find_tk', e.target.value)}
              className={textareaStyles}
            />
          </Field>
        </FormSection>

        <FormSection title={t('nav.categories')} description={t('shops.categoriesText')}>
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1">
              <SearchIcon className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-neutral-400" />
              <input
                type="search"
                value={categorySearch}
                onChange={(e) => setCategorySearch(e.target.value)}
                placeholder={t('shops.findCategory')}
                className="h-11 w-full rounded-2xl bg-surface pr-4 pl-10 text-sm outline-none placeholder:text-neutral-500 focus:bg-card focus:ring-2 focus:ring-brand-600 dark:focus:ring-brand-500"
              />
            </div>
            <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 dark:text-brand-300">
              {t('shops.selected', { number: values.category_ids.length })}
            </span>
          </div>

          {categories.isPending && <p className="text-sm text-neutral-500">{t('common.loading')}</p>}
          {categories.error && <ErrorMessage error={categories.error} />}
          {categories.data && visibleCategories.length === 0 && (
            <p className="text-sm text-neutral-500">{t('common.nothingFound')}</p>
          )}

          <div className="flex max-h-72 flex-wrap gap-2 overflow-y-auto">
            {visibleCategories.map((category) => {
              const selected = values.category_ids.includes(category.id)
              return (
                <button
                  key={category.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => toggleCategory(category.id)}
                  className={cn(
                    'inline-flex h-9 items-center gap-1.5 rounded-full px-3.5 text-sm font-medium transition',
                    selected
                      ? 'bg-brand-600 text-white hover:bg-brand-700'
                      : 'bg-surface text-neutral-700 hover:bg-surface-strong',
                  )}
                >
                  {selected && <CheckIcon className="size-3.5" />}
                  {getCategoryLabel(category.id)}
                </button>
              )
            })}
          </div>
        </FormSection>

        <FormSection title={t('form.visibility')} description={t('shops.visibilityText')}>
          <ToggleField
            label={t('common.showInApp')}
            checked={values.is_active}
            onChange={(isActive) => change('is_active', isActive)}
          />
        </FormSection>

        <FormActions
          cancelTo="/shops"
          submitLabel={submitLabel}
          isSaving={isSaving}
          hasChanges={hasChanges}
          error={error}
        />
      </FormCard>
    </form>
  )
}
