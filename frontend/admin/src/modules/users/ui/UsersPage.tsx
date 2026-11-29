import { useState, type SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { SearchIcon, UsersIcon } from '../../../components/icons'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import { Segmented } from '../../../components/ui/Segmented'
import { Select } from '../../../components/ui/Select'
import { TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { cellStyles, headCellStyles, headRowStyles, rowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { cn } from '../../../lib/cn'
import { useAuthStore } from '../../../stores/auth'
import { confirmAction } from '../../../stores/dialog'
import type { User, UserRole } from '../../../types/auth'
import { useSetUserRole, useUsers } from '../hooks/useUsers'

type RoleFilter = 'all' | UserRole

const roleAvatarStyles: Record<UserRole, string> = {
  user: 'bg-surface text-neutral-600',
  seller: 'bg-gold-100 text-gold-800 dark:text-gold-300',
  admin: 'bg-brand-600 text-white',
}

export function UsersPage() {
  const { t } = useTranslation()

  const roleLabels: Record<UserRole, string> = {
    user: t('users.roles.user'),
    seller: t('users.roles.seller'),
    admin: t('users.roles.admin'),
  }

  const roleOptions: { value: UserRole; label: string }[] = [
    { value: 'user', label: roleLabels.user },
    { value: 'seller', label: roleLabels.seller },
    { value: 'admin', label: roleLabels.admin },
  ]

  const roleFilterOptions: { value: RoleFilter; label: string }[] = [
    { value: 'all', label: t('users.filter.all') },
    { value: 'user', label: t('users.filter.users') },
    { value: 'seller', label: t('users.filter.sellers') },
    { value: 'admin', label: t('users.filter.admins') },
  ]

  const currentUserId = useAuthStore((state) => state.user?.id)
  const [page, setPage] = useState(1)
  const [roleFilter, setRoleFilter] = useState<RoleFilter>('all')
  const [search, setSearch] = useState('')
  const { data, isPending, error } = useUsers(page, roleFilter === 'all' ? undefined : roleFilter, search)
  const setRole = useSetUserRole()

  function handleSearch(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setSearch(String(new FormData(event.currentTarget).get('q') ?? '').trim())
    setPage(1)
  }

  async function handleRoleChange(user: User, role: UserRole) {
    if (role === user.role) return

    const confirmed = await confirmAction({
      title: t('users.changeRoleTitle'),
      message: t('users.changeRoleMessage', { phone: user.phone, role: roleLabels[role] }),
      confirmLabel: t('common.edit'),
    })
    if (confirmed) setRole.mutate({ id: user.id, role })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader title={t('nav.users')} description={t('users.description')} />

      {setRole.error && <ErrorMessage error={setRole.error} />}

      <TableCard
        toolbar={
          <>
            <form onSubmit={handleSearch} className="relative w-full sm:w-72">
              <SearchIcon className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-neutral-400" />
              <input
                type="search"
                name="q"
                placeholder={t('users.searchPlaceholder')}
                className="h-11 w-full rounded-2xl bg-surface pr-4 pl-10 text-sm outline-none placeholder:text-neutral-500 focus:bg-card focus:ring-2 focus:ring-brand-600 dark:focus:ring-brand-500"
              />
            </form>
            <Segmented
              label={t('users.role')}
              options={roleFilterOptions}
              value={roleFilter}
              onChange={(next) => {
                setRoleFilter(next)
                setPage(1)
              }}
              className="w-full sm:w-auto sm:min-w-96"
            />
          </>
        }
        footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}
      >
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty icon={UsersIcon} title={t('users.notFound')} description={t('users.notFoundText')} />
        )}

        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('users.user')}</th>
                  <th className={headCellStyles}>{t('users.role')}</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((user) => (
                  <tr key={user.id} className={rowStyles}>
                    <td className={cellStyles}>
                      <div className="flex items-center gap-3">
                        <span
                          className={cn(
                            'flex size-10 shrink-0 items-center justify-center rounded-full text-sm font-bold',
                            roleAvatarStyles[user.role],
                          )}
                        >
                          {user.name ? user.name.charAt(0).toUpperCase() : user.phone.slice(-2)}
                        </span>
                        <div>
                          <p className="font-semibold text-neutral-900">{user.phone}</p>
                          <p className="text-xs text-neutral-500">
                            {user.name ?? t('users.noName')} · ID {user.id}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className={cellStyles}>
                      {user.id === currentUserId ? (
                        <span className="inline-flex rounded-full bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 dark:text-brand-300">
                          {roleLabels[user.role]} · {t('users.itsYou')}
                        </span>
                      ) : (
                        <Select
                          ariaLabel={t('users.roleOf', { phone: user.phone })}
                          options={roleOptions}
                          value={user.role}
                          disabled={setRole.isPending}
                          onChange={(role) => handleRoleChange(user, role)}
                          size="sm"
                          className="w-48"
                        />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </TableCard>
    </div>
  )
}
