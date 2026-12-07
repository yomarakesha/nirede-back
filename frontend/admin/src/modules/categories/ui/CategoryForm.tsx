import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { z } from 'zod'
import { Field } from '../../../components/ui/Field'
import { inputStyles, textareaStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection } from '../../../components/ui/FormLayout'
import { SearchSelect } from '../../../components/ui/SearchSelect'
import { ToggleField } from '../../../components/ui/ToggleField'
import { useUnsavedChangesWarning } from '../../../hooks/useUnsavedChangesWarning'
import type { CategoryInput } from '../../../types/category'
import { ImageField } from '../../uploads/ui/ImageField'
import { categorySchema, formValuesToCategoryInput, type CategoryFormValues } from '../categoryForm'
import { useCategoryOptions } from '../hooks/useCategories'

type CategoryFormProps = {
  categoryId?: number
  initialValues: CategoryFormValues
  submitLabel: string
  isSaving: boolean
  error: Error | null
  onSubmit: (values: CategoryInput) => void
}

export function CategoryForm({ categoryId, initialValues, submitLabel, isSaving, error, onSubmit }: CategoryFormProps) {
  const { t } = useTranslation()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState<Record<string, string[] | undefined>>({})
  const options = useCategoryOptions()

  const parentOptions =
    options.data?.items
      .filter((category) => category.id !== categoryId)
      .map((category) => ({ value: String(category.id), label: category.name_ru })) ?? []

  const hasChanges = JSON.stringify(values) !== JSON.stringify(initialValues)
  useUnsavedChangesWarning(hasChanges && !isSaving)

  function change<Key extends keyof CategoryFormValues>(key: Key, value: CategoryFormValues[Key]) {
    setValues({ ...values, [key]: value })
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = categorySchema.safeParse(values)
    if (!result.success) {
      setErrors(z.flattenError(result.error).fieldErrors)
      return
    }

    setErrors({})
    onSubmit(formValuesToCategoryInput(values))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection title={t('form.main')} description={t('categories.mainText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('form.nameRu')} error={errors.name_ru?.[0]}>
              <input
                value={values.name_ru}
                onChange={(e) => change('name_ru', e.target.value)}
                placeholder="Платья"
                className={inputStyles}
              />
            </Field>
            <Field label={t('form.nameTk')} error={errors.name_tk?.[0]}>
              <input
                value={values.name_tk}
                onChange={(e) => change('name_tk', e.target.value)}
                placeholder="Köýnekler"
                className={inputStyles}
              />
            </Field>
          </div>
          <Field label={t('categories.parent')} hint={t('categories.parentHint')}>
            <SearchSelect
              options={parentOptions}
              value={values.parent_id}
              onChange={(parentId) => change('parent_id', parentId)}
              placeholder={t('categories.findSection')}
              emptyOption={t('categories.topLevel')}
            />
          </Field>
          <Field
            label="Slug"
            error={errors.slug?.[0]}
            hint={t('categories.slugHint')}
          >
            <input
              value={values.slug}
              onChange={(e) => change('slug', e.target.value)}
              placeholder="women-dresses"
              className={`${inputStyles} font-mono`}
            />
          </Field>
        </FormSection>

        <FormSection title={t('categories.subtitle')} description={t('categories.subtitleText')}>
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label={t('common.russian')} error={errors.subtitle_ru?.[0]}>
              <input
                value={values.subtitle_ru}
                onChange={(e) => change('subtitle_ru', e.target.value)}
                placeholder="Женская, мужская"
                className={inputStyles}
              />
            </Field>
            <Field label={t('common.turkmen')} error={errors.subtitle_tk?.[0]}>
              <input
                value={values.subtitle_tk}
                onChange={(e) => change('subtitle_tk', e.target.value)}
                placeholder="Aýal, erkek"
                className={inputStyles}
              />
            </Field>
          </div>
        </FormSection>

        <FormSection title={t('categories.icon')} description={t('categories.iconText')}>
          <ImageField label={t('categories.iconFile')} value={values.icon} onChange={(icon) => change('icon', icon)} />
        </FormSection>

        <FormSection
          title={t('categories.search')}
          description={t('categories.searchText')}
        >
          <Field label={t('common.russian')}>
            <textarea
              value={values.search_aliases_ru}
              onChange={(e) => change('search_aliases_ru', e.target.value)}
              placeholder="сарафан, вечернее платье"
              className={textareaStyles}
            />
          </Field>
          <Field label={t('common.turkmen')}>
            <textarea
              value={values.search_aliases_tk}
              onChange={(e) => change('search_aliases_tk', e.target.value)}
              className={textareaStyles}
            />
          </Field>
        </FormSection>

        <FormSection title={t('form.visibility')} description={t('categories.visibilityText')}>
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
          cancelTo="/categories"
          submitLabel={submitLabel}
          isSaving={isSaving}
          hasChanges={hasChanges}
          error={error}
        />
      </FormCard>
    </form>
  )
}
