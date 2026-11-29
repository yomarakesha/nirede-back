import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'
import { PageHeader } from '../../../components/ui/PageHeader'
import { emptyCategoryForm } from '../categoryForm'
import { useCreateCategory } from '../hooks/useCategories'
import { CategoryForm } from './CategoryForm'

export function CategoryCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const createCategory = useCreateCategory()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.categories'), to: '/categories' }, { label: t('categories.new') }]}
        title={t('categories.new')}
        description={t('categories.newText')}
      />
      <CategoryForm
        initialValues={emptyCategoryForm}
        submitLabel={t('categories.create')}
        isSaving={createCategory.isPending}
        error={createCategory.error}
        onSubmit={(values) => createCategory.mutate(values, { onSuccess: () => navigate('/categories') })}
      />
    </div>
  )
}
