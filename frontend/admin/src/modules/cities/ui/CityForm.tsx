import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { z } from 'zod'
import { Field } from '../../../components/ui/Field'
import { inputStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection } from '../../../components/ui/FormLayout'
import { ToggleField } from '../../../components/ui/ToggleField'
import { useUnsavedChangesWarning } from '../../../hooks/useUnsavedChangesWarning'
import type { CityInput } from '../../../types/city'
import { citySchema } from '../cityForm'

type CityFormProps = {
  initialValues: CityInput
  submitLabel: string
  isSaving: boolean
  error: Error | null
  onSubmit: (values: CityInput) => void
}

export function CityForm({ initialValues, submitLabel, isSaving, error, onSubmit }: CityFormProps) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState<Record<string, string[] | undefined>>({})

  const hasChanges = JSON.stringify(values) !== JSON.stringify(initialValues)
  useUnsavedChangesWarning(hasChanges && !isSaving)

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = citySchema.safeParse(values)
    if (!result.success) {
      setErrors(z.flattenError(result.error).fieldErrors)
      return
    }

    setErrors({})
    onSubmit(result.data)
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection title={t('form.name')} description={t('cities.nameText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('common.russian')} error={errors.name_ru?.[0]}>
              <input
                value={values.name_ru}
                onChange={(event) => setValues({ ...values, name_ru: event.target.value })}
                placeholder="Ашхабад"
                className={inputStyles}
              />
            </Field>
            <Field label={t('common.turkmen')} error={errors.name_tk?.[0]}>
              <input
                value={values.name_tk}
                onChange={(event) => setValues({ ...values, name_tk: event.target.value })}
                placeholder="Aşgabat"
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection title={t('form.visibility')} description={t('cities.visibilityText')}>
          <ToggleField
            label={t('common.showInApp')}
            checked={values.is_active}
            onChange={(isActive) => setValues({ ...values, is_active: isActive })}
          />
        </FormSection>

        <FormActions
          cancelTo="/cities"
          submitLabel={submitLabel}
          isSaving={isSaving}
          hasChanges={hasChanges}
          error={error}
        />
      </FormCard>
    </form>
  )
}
