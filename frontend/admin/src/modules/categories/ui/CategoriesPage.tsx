import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { PlusIcon, TagIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Select } from '../../../components/ui/Select'
import {
  CellIcon,
  PrimaryCell,
  RowActions,
  TableCard,
  TableEmpty,
  TableError,
  TableSkeleton,
} from '../../../components/ui/Table'
import { cellStyles, headCellStyles, headRowStyles, rowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { confirmAction } from '../../../stores/dialog'
import type { Category } from '../../../types/category'
import { buildCategoryTree } from '../categoryTree'
import { useCategoryOptions, useDeleteCategory } from '../hooks/useCategories'
import { CategoryTreeIndent } from './CategoryTreeIndent'

export function CategoriesPage() {
  const { t } = useTranslation()
  const [rootId, setRootId] = useState<number | undefined>(undefined)
  const { data, isPending, error } = useCategoryOptions()
  const deleteCategory = useDeleteCategory()

  const allRows = buildCategoryTree(data?.items ?? [])
  const rows = rootId === undefined ? allRows : buildCategoryTree(data?.items ?? [], rootId)
  const sections = allRows.filter((row) => row.depth === 0 && row.childCount > 0)

  const filterOptions = [
    { value: '', label: t('categories.allCategories') },
    ...sections.map(({ category }) => ({
      value: String(category.id),
      label: t('categories.subcategoriesOf', { name: category.name_ru }),
    })),
  ]

  const counter =
    rootId === undefined
      ? t('categories.count', { count: rows.length })
      : t('categories.subcategories', { count: Math.max(rows.length - 1, 0) })

  async function handleDelete(category: Category) {
    const confirmed = await confirmAction({
      title: t('categories.deleteTitle'),
      message: t('form.deleteForever', { name: category.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deleteCategory.mutate(category.id)
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={t('nav.categories')}
        description={t('categories.description')}
        actions={
          <Link to="/categories/new" className={buttonStyles()}>
            <PlusIcon className="size-4" />
            {t('categories.add')}
          </Link>
        }
      />

      {deleteCategory.error && <ErrorMessage error={deleteCategory.error} />}

      <TableCard
        toolbar={
          <>
            <Select
              ariaLabel={t('categories.section')}
              options={filterOptions}
              value={rootId === undefined ? '' : String(rootId)}
              onChange={(value) => setRootId(value ? Number(value) : undefined)}
              className="w-full sm:w-72"
            />
            {data && <span className="text-sm text-neutral-500 sm:ml-auto">{counter}</span>}
          </>
        }
      >
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && rows.length === 0 && (
          <TableEmpty
            icon={TagIcon}
            title={rootId ? t('categories.emptySection') : t('categories.empty')}
            description={t('categories.emptyText')}
            action={
              <Link to="/categories/new" className={buttonStyles()}>
                {t('categories.add')}
              </Link>
            }
          />
        )}

        {rows.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('categories.category')}</th>
                  <th className={headCellStyles}>Slug</th>
                  <th className={headCellStyles}>{t('categories.subcategoriesColumn')}</th>
                  <th className={headCellStyles}>{t('categories.order')}</th>
                  <th className={headCellStyles}>{t('table.status')}</th>
                  <th className={headCellStyles}>
                    <span className="sr-only">{t('table.actions')}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => {
                  const { category, childCount } = row

                  return (
                    <tr key={category.id} className={rowStyles}>
                      <td className={cellStyles}>
                        <CategoryTreeIndent row={row}>
                          <PrimaryCell
                            to={`/categories/${category.id}`}
                            title={category.name_ru}
                            subtitle={category.name_tk}
                            leading={
                              category.icon_url ? (
                                <img
                                  src={category.icon_url}
                                  alt=""
                                  className="size-10 shrink-0 rounded-xl bg-surface object-cover"
                                />
                              ) : (
                                <CellIcon icon={TagIcon} />
                              )
                            }
                          />
                        </CategoryTreeIndent>
                      </td>
                      <td className={cellStyles}>
                        <code className="rounded-lg bg-surface px-2 py-1 font-mono text-xs text-neutral-700">
                          {category.slug}
                        </code>
                      </td>
                      <td className={`${cellStyles} whitespace-nowrap`}>
                        {childCount > 0 ? (
                          <span className="inline-flex rounded-full bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700 dark:text-brand-300">
                            {t('categories.subcategories', { count: childCount })}
                          </span>
                        ) : (
                          <span className="text-neutral-400">—</span>
                        )}
                      </td>
                      <td className={`${cellStyles} text-neutral-700`}>{category.sort_order}</td>
                      <td className={cellStyles}>
                        <ActiveBadge active={category.is_active} />
                      </td>
                      <td className={cellStyles}>
                        <RowActions
                          editTo={`/categories/${category.id}`}
                          onDelete={() => handleDelete(category)}
                          disabled={deleteCategory.isPending}
                        />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </TableCard>
    </div>
  )
}
