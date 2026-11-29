import type { Category } from '../../types/category'

export type CategoryTreeRow = {
  category: Category
  depth: number
  isLast: boolean
  linesThrough: boolean[]
  childCount: number
}

function byOrder(a: Category, b: Category) {
  return a.sort_order - b.sort_order || a.name_ru.localeCompare(b.name_ru, 'ru')
}

function getChildrenByParent(categories: Category[]) {
  const ids = new Set(categories.map((category) => category.id))
  const childrenByParent = new Map<number | null, Category[]>()

  for (const category of categories) {
    const parentId = category.parent_id !== null && ids.has(category.parent_id) ? category.parent_id : null
    childrenByParent.set(parentId, [...(childrenByParent.get(parentId) ?? []), category])
  }

  for (const children of childrenByParent.values()) children.sort(byOrder)
  return childrenByParent
}

export function buildCategoryTree(categories: Category[], rootId?: number) {
  const childrenByParent = getChildrenByParent(categories)
  const rows: CategoryTreeRow[] = []

  function addBranch(category: Category, depth: number, isLast: boolean, linesThrough: boolean[]) {
    const children = childrenByParent.get(category.id) ?? []
    rows.push({ category, depth, isLast, linesThrough, childCount: children.length })

    const childLines = depth === 0 ? [] : [...linesThrough, !isLast]
    children.forEach((child, index) => addBranch(child, depth + 1, index === children.length - 1, childLines))
  }

  const roots = rootId === undefined ? (childrenByParent.get(null) ?? []) : categories.filter((category) => category.id === rootId)
  roots.forEach((root, index) => addBranch(root, 0, index === roots.length - 1, []))

  return rows
}
