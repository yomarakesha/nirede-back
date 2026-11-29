import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { z } from 'zod'
import { Field } from '../../../components/ui/Field'
import { inputStyles, textareaStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection } from '../../../components/ui/FormLayout'
import { SearchSelect } from '../../../components/ui/SearchSelect'
import { Select } from '../../../components/ui/Select'
import { ToggleField } from '../../../components/ui/ToggleField'
import { useUnsavedChangesWarning } from '../../../hooks/useUnsavedChangesWarning'
import type { MallInput, MallLayout } from '../../../types/mall'
import { useCityOptions } from '../../cities/hooks/useCities'
import { formValuesToMallInput, mallSchema, type MallFormValues } from '../mallForm'

type MallFormProps = {
  initialValues: MallFormValues
  submitLabel: string
  isSaving: boolean
  error: Error | null
  onSubmit: (values: MallInput) => void
}

export function MallForm({ initialValues, submitLabel, isSaving, error, onSubmit }: MallFormProps) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState<Record<string, string[] | undefined>>({})
  const cities = useCityOptions()

  const layoutOptions: { value: MallLayout; label: string }[] = [
    { value: 'floors', label: t('malls.layoutFloors') },
    { value: 'rows', label: t('malls.layoutRows') },
  ]
  const cityOptions = cities.data?.items.map((city) => ({ value: String(city.id), label: city.name_ru })) ?? []

  const hasChanges = JSON.stringify(values) !== JSON.stringify(initialValues)
  useUnsavedChangesWarning(hasChanges && !isSaving)

  function change<Key extends keyof MallFormValues>(key: Key, value: MallFormValues[Key]) {
    setValues({ ...values, [key]: value })
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = mallSchema.safeParse(values)
    if (!result.success) {
      setErrors(z.flattenError(result.error).fieldErrors)
      return
    }

    setErrors({})
    onSubmit(formValuesToMallInput(values))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection title={t('form.main')} description={t('malls.mainText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('form.nameRu')} error={errors.name_ru?.[0]}>
              <input
                value={values.name_ru}
                onChange={(e) => change('name_ru', e.target.value)}
                placeholder="Беркарар"
                className={inputStyles}
              />
            </Field>
            <Field label={t('form.nameTk')} error={errors.name_tk?.[0]}>
              <input
                value={values.name_tk}
                onChange={(e) => change('name_tk', e.target.value)}
                placeholder="Berkarar"
                className={inputStyles}
              />
            </Field>
            <Field label={t('cities.city')} error={errors.city_id?.[0]}>
              <SearchSelect
                options={cityOptions}
                value={values.city_id}
                onChange={(cityId) => change('city_id', cityId)}
                placeholder={cities.isPending ? t('common.loading') : t('validation.chooseCity')}
              />
            </Field>
            <Field label={t('form.phone')} error={errors.phone?.[0]}>
              <input
                type="tel"
                value={values.phone}
                onChange={(e) => change('phone', e.target.value)}
                placeholder="+99312754000"
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection title={t('form.address')} description={t('malls.addressText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('common.russian')} error={errors.address_ru?.[0]}>
              <input
                value={values.address_ru}
                onChange={(e) => change('address_ru', e.target.value)}
                placeholder="ул. Ататюрка, 80"
                className={inputStyles}
              />
            </Field>
            <Field label={t('common.turkmen')} error={errors.address_tk?.[0]}>
              <input
                value={values.address_tk}
                onChange={(e) => change('address_tk', e.target.value)}
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection
          title={t('malls.layout')}
          description={t('malls.layoutText')}
        >
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('malls.layoutLabel')}>
              <Select options={layoutOptions} value={values.layout} onChange={(layout) => change('layout', layout)} />
            </Field>
            {values.layout === 'floors' && (
              <Field label={t('malls.floorsCount')} error={errors.floors_count?.[0]} hint={t('malls.floorsHint')}>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={values.floors_count}
                  onChange={(e) => change('floors_count', e.target.value)}
                  className={inputStyles}
                />
              </Field>
            )}
          </div>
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

        <FormSection title={t('form.description')} description={t('malls.descriptionText')}>
          <Field label={t('common.russian')}>
            <textarea
              value={values.description_ru}
              onChange={(e) => change('description_ru', e.target.value)}
              placeholder="Крупный торговый центр с кинотеатром и фудкортом."
              className={textareaStyles}
            />
          </Field>
          <Field label={t('common.turkmen')}>
            <textarea
              value={values.description_tk}
              onChange={(e) => change('description_tk', e.target.value)}
              className={textareaStyles}
            />
          </Field>
        </FormSection>

        <FormSection title={t('form.visibility')} description={t('malls.visibilityText')}>
          <ToggleField
            label={t('common.showInApp')}
            checked={values.is_active}
            onChange={(isActive) => change('is_active', isActive)}
          />
          <div className="sm:max-w-48">
            <Field label={t('form.sortOrder')} hint={t('form.sortHint')}>
              <input
                type="number"
                value={values.sort_order}
                onChange={(e) => change('sort_order', e.target.value)}
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormActions
          cancelTo="/malls"
          submitLabel={submitLabel}
          isSaving={isSaving}
          hasChanges={hasChanges}
          error={error}
        />
      </FormCard>
    </form>
  )
}
