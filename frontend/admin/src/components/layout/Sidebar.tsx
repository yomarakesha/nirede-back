import { useTranslation } from 'react-i18next'
import { NavLink } from 'react-router'
import { navSections } from '../../app/nav'
import { cn } from '../../lib/cn'
import { useLogout } from '../../modules/auth/hooks/useAuth'
import { usePendingCounts } from '../../modules/dashboard/hooks/useDashboard'
import { useAuthStore } from '../../stores/auth'
import { CloseIcon, LogoutIcon } from '../icons'
import { Logo } from '../Logo'
import { LanguageSelect } from './LanguageSelect'

type SidebarProps = {
  onNavigate?: () => void
  onClose?: () => void
}

export function Sidebar({ onNavigate, onClose }: SidebarProps) {
  const { t } = useTranslation()
  const user = useAuthStore((state) => state.user)
  const logout = useLogout()
  const userName = user?.name || t('layout.administrator')
  const pending = usePendingCounts()

  const badges: Record<string, number> = {
    '/promotions': pending.promotions,
    '/seller-applications': pending.sellerApplications,
    '/change-requests': pending.changeRequests,
  }

  return (
    <div className="flex h-full flex-col border-r border-neutral-200/70 bg-card">
      <div className="flex h-[72px] shrink-0 items-center px-5">
        <Logo subtitle={t('app.adminPanel')} />
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="-mr-1 ml-auto flex size-11 items-center justify-center rounded-full bg-surface text-neutral-500 hover:bg-surface-strong hover:text-neutral-800"
            aria-label={t('layout.closeMenu')}
          >
            <CloseIcon className="size-5" />
          </button>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-3 pt-2 pb-5">
        {navSections.map((section) => (
          <div key={section.title} className="mb-5 last:mb-0">
            <p className="mb-1.5 px-3 text-xs font-semibold text-neutral-400">{t(section.title)}</p>
            <ul className="space-y-1">
              {section.items.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.to === '/'}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      cn(
                        'group flex h-11 items-center gap-3 rounded-2xl px-3 text-sm font-medium transition-colors',
                        isActive
                          ? 'bg-brand-600 text-white'
                          : 'text-neutral-600 hover:bg-surface hover:text-neutral-900',
                      )
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <item.icon
                          className={cn(
                            'size-5 shrink-0',
                            isActive ? 'text-white' : 'text-neutral-400 group-hover:text-neutral-600',
                          )}
                        />
                        <span className="flex-1 truncate">{t(item.label)}</span>
                        {badges[item.to] ? (
                          <span
                            className={cn(
                              'min-w-6 rounded-full px-2 py-0.5 text-center text-xs font-semibold',
                              isActive ? 'bg-white/20 text-white' : 'bg-brand-100 text-brand-700 dark:text-brand-300',
                            )}
                          >
                            {badges[item.to]}
                          </span>
                        ) : null}
                      </>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      <div className="shrink-0 space-y-2 p-3">
        {onClose && <LanguageSelect />}
        <div className="flex items-center gap-3 rounded-2xl bg-surface p-2.5">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">
            {userName.charAt(0)}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-neutral-900">{userName}</p>
            <p className="truncate text-xs text-neutral-500">{user?.phone}</p>
          </div>
          <button
            type="button"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
            className="flex size-10 items-center justify-center rounded-full text-neutral-500 hover:bg-card hover:text-neutral-800"
            aria-label={t('layout.logout')}
            title={t('layout.logout')}
          >
            <LogoutIcon className="size-5" />
          </button>
        </div>
      </div>
    </div>
  )
}
