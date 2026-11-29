import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router'
import { TrashIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormSkeleton } from '../../../components/ui/FormLayout'
import { PageHeader } from '../../../components/ui/PageHeader'
import { confirmAction } from '../../../stores/dialog'
import { categoryToFormValues } from '../categoryForm'
import { useCategory, useDeleteCategory, useUpdateCategory } from '../hooks/useCategories'
import { CategoryForm } from './CategoryForm'

export function CategoryEditPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const categoryId = Number(useParams().id)
  const { data: category, isPending, error } = useCategory(categoryId)
  const updateCategory = useUpdateCategory(categoryId)
  const deleteCategory = useDeleteCategory()

  async function handleDelete() {
    if (!category) return
    const confirmed = await confirmAction({
      title: t('categories.deleteTitle'),
      message: t('form.deleteForever', { name: category.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deleteCategory.mutate(category.id, { onSuccess: () => navigate('/categories') })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.categories'), to: '/categories' }, { label: category?.name_ru ?? t('categories.category') }]}
        title={category?.name_ru ?? t('categories.category')}
        description={category ? `${category.name_tk} · ${category.slug}` : undefined}
        meta={category && <ActiveBadge active={category.is_active} />}
        actions={
          category && (
            <Button variant="danger" onClick={handleDelete} loading={deleteCategory.isPending}>
              <TrashIcon className="size-4" />
              {t('common.delete')}
            </Button>
          )
        }
      />

      {deleteCategory.error && <ErrorMessage error={deleteCategory.error} />}
      {isPending && <FormSkeleton />}
      {error && <ErrorMessage error={error} />}

      {category && (
        <CategoryForm
          key={category.id}
          categoryId={category.id}
          initialValues={categoryToFormValues(category)}
          submitLabel={t('common.save')}
          isSaving={updateCategory.isPending}
          error={updateCategory.error}
          onSubmit={(values) => updateCategory.mutate(values, { onSuccess: () => navigate('/categories') })}
        />
      )}
    </div>
  )
}
