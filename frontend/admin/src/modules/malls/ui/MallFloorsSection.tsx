import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { PlusIcon, TrashIcon } from '../../../components/icons'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { Field } from '../../../components/ui/Field'
import { inputStyles } from '../../../components/ui/fieldStyles'
import { FormActions, FormCard, FormSection, FormSkeleton } from '../../../components/ui/FormLayout'
import { RowActionButton } from '../../../components/ui/Table'
import type { MallFloor } from '../../../types/mall'
import { useMallDetails, useReplaceMallFloors } from '../hooks/useMalls'
import { floorsSchema, floorToFormValues, formValuesToFloor, type FloorFormValues } from '../mallForm'

function FloorsForm({ mallId, initialFloors }: { mallId: number; initialFloors: MallFloor[] }) {
  const { t } = useTranslation()
  const initialValues = initialFloors.map(floorToFormValues)
  const [floors, setFloors] = useState(initialValues)
  const [problems, setProblems] = useState<string[]>([])
  const replaceFloors = useReplaceMallFloors(mallId)
  const hasChanges = JSON.stringify(floors) !== JSON.stringify(initialValues)

  function changeFloor(index: number, changes: Partial<FloorFormValues>) {
    setFloors(floors.map((floor, i) => (i === index ? { ...floor, ...changes } : floor)))
  }

  function addFloor() {
    const nextNumber = floors.length === 0 ? 1 : Math.max(...floors.map((floor) => Number(floor.number) || 0)) + 1
    setFloors([...floors, { number: String(nextNumber), label_ru: '', label_tk: '', summary_ru: '', summary_tk: '' }])
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()

    const result = floorsSchema.safeParse(floors)
    if (!result.success) {
      setProblems(
        result.error.issues.map((issue) =>
          t('malls.floorProblem', { number: Number(issue.path[0]) + 1, problem: issue.message }),
        ),
      )
      return
    }

    const numbers = floors.map((floor) => Number(floor.number))
    if (new Set(numbers).size !== numbers.length) {
      setProblems([t('malls.duplicateFloors')])
      return
    }

    setProblems([])
    replaceFloors.mutate(floors.map(formValuesToFloor))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <FormCard>
        <FormSection
          title={t('malls.layoutFloors')}
          description={t('malls.floorsText')}
        >
          {floors.length === 0 && (
            <p className="rounded-2xl bg-surface px-4 py-6 text-center text-sm text-neutral-500">{t('malls.noFloors')}</p>
          )}

          {floors.map((floor, index) => (
            <div key={index} className="space-y-4 rounded-2xl bg-surface p-4">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-bold text-neutral-900">
                  <span className="flex size-8 items-center justify-center rounded-xl bg-brand-600 text-white">
                    {floor.number || '?'}
                  </span>
                  {t('malls.floorWord')}
                </span>
                <RowActionButton
                  label={t('malls.removeFloor')}
                  icon={TrashIcon}
                  tone="danger"
                  onClick={() => setFloors(floors.filter((_, i) => i !== index))}
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <Field label={t('form.number')}>
                  <input
                    type="number"
                    min={0}
                    max={500}
                    value={floor.number}
                    onChange={(e) => changeFloor(index, { number: e.target.value })}
                    className={inputStyles}
                  />
                </Field>
                <Field label={t('form.nameRu')} hint={t('form.optional')}>
                  <input
                    value={floor.label_ru}
                    onChange={(e) => changeFloor(index, { label_ru: e.target.value })}
                    placeholder="Цокольный"
                    className={inputStyles}
                  />
                </Field>
                <Field label={t('form.nameTk')} hint={t('form.optional')}>
                  <input
                    value={floor.label_tk}
                    onChange={(e) => changeFloor(index, { label_tk: e.target.value })}
                    className={inputStyles}
                  />
                </Field>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label={t('malls.floorSummaryRu')}>
                  <input
                    value={floor.summary_ru}
                    onChange={(e) => changeFloor(index, { summary_ru: e.target.value })}
                    placeholder="Обувь, телефоны, золото"
                    className={inputStyles}
                  />
                </Field>
                <Field label={t('malls.floorSummaryTk')}>
                  <input
                    value={floor.summary_tk}
                    onChange={(e) => changeFloor(index, { summary_tk: e.target.value })}
                    className={inputStyles}
                  />
                </Field>
              </div>
            </div>
          ))}

          <button
            type="button"
            onClick={addFloor}
            className="flex w-full items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-neutral-200 py-3 text-sm font-semibold text-neutral-600 transition hover:border-brand-300 hover:text-brand-700 dark:hover:text-brand-300"
          >
            <PlusIcon className="size-4" />
            {t('malls.addFloor')}
          </button>

          {problems.map((problem) => (
            <p key={problem} className="text-sm font-medium text-rose-600 dark:text-rose-300">
              {problem}
            </p>
          ))}
        </FormSection>

        <FormActions
          cancelTo="/malls"
          submitLabel={t('malls.saveFloors')}
          isSaving={replaceFloors.isPending}
          hasChanges={hasChanges}
          error={replaceFloors.error}
        />
      </FormCard>
    </form>
  )
}

export function MallFloorsSection({ mallId }: { mallId: number }) {
  const details = useMallDetails(mallId)

  if (details.isPending) return <FormSkeleton />
  if (details.error) return <ErrorMessage error={details.error} />
  return <FloorsForm key={mallId} mallId={mallId} initialFloors={details.data.floors} />
}
