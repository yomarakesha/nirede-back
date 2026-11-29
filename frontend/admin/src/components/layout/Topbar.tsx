import type { SubmitEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router'
import { useTheme } from '../../hooks/useTheme'
import { usePendingCounts } from '../../modules/dashboard/hooks/useDashboard'
import { BellIcon, MenuIcon, MoonIcon, SearchIcon, SunIcon } from '../icons'
import { Logo } from '../Logo'
import { LanguageSelect } from './LanguageSelect'

const roundButton =
  'relative flex size-11 shrink-0 items-center justify-center rounded-full bg-surface text-neutral-600 transition hover:bg-surface-strong hover:text-neutral-900'

export function Topbar({ onMenuClick }: { onMenuClick: () => void }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const pending = usePendingCounts()
  const hasPending = pending.promotions + pending.sellerApplications + pending.changeRequests > 0
  const { isDark, toggleTheme } = useTheme()
  const themeLabel = isDark ? t('layout.lightTheme') : t('layout.darkTheme')

  function handleSearch(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const query = String(new FormData(form).get('q') ?? '').trim()
    navigate(query ? `/shops?q=${encodeURIComponent(query)}` : '/shops')
    form.reset()
  }

  return (
    <header className="sticky top-0 z-20 flex h-[72px] items-center gap-3 border-b border-neutral-200/70 bg-card/90 px-4 backdrop-blur sm:px-6 lg:px-8">
      <button type="button" onClick={onMenuClick} className={`${roundButton} lg:hidden`} aria-label={t('layout.openMenu')}>
        <MenuIcon className="size-5" />
      </button>

      <div className="sm:hidden">
        <Logo />
      </div>

      <form onSubmit={handleSearch} className="relative hidden w-full max-w-md sm:block">
        <SearchIcon className="pointer-events-none absolute top-1/2 left-4 size-[18px] -translate-y-1/2 text-neutral-400" />
        <input
          type="search"
          name="q"
          placeholder={t('layout.searchShops')}
          className="h-11 w-full rounded-full bg-surface pr-4 pl-11 text-sm outline-none placeholder:text-neutral-400 focus:bg-card focus:ring-2 focus:ring-brand-600 dark:focus:ring-brand-500"
        />
      </form>

      <div className="ml-auto flex items-center gap-2">
        <LanguageSelect className="hidden w-36 sm:block" />
        <button type="button" onClick={toggleTheme} className={roundButton} aria-label={themeLabel} title={themeLabel}>
          {isDark ? <SunIcon className="size-5" /> : <MoonIcon className="size-5" />}
        </button>
        <Link to="/" className={roundButton} aria-label={t('layout.pendingReview')} title={t('layout.pendingReview')}>
          <BellIcon className="size-5" />
          {hasPending && <span className="absolute top-2.5 right-2.5 size-2.5 rounded-full bg-rose-500 ring-2 ring-surface" />}
        </Link>
      </div>
    </header>
  )
}
