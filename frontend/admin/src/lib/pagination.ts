import type { Page, PageParams } from '../types/common'

export const PAGE_SIZE = 20

const MAX_LIMIT = 100

export function getOffset(page: number) {
  return (page - 1) * PAGE_SIZE
}

export async function fetchAllPages<T>(getPage: (params: PageParams) => Promise<Page<T>>): Promise<Page<T>> {
  const first = await getPage({ limit: MAX_LIMIT, offset: 0 })
  const items = [...first.items]

  while (items.length < first.total) {
    const page = await getPage({ limit: MAX_LIMIT, offset: items.length })
    if (page.items.length === 0) break
    items.push(...page.items)
  }

  return { items, total: first.total }
}
