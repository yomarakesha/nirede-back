import { Link } from 'react-router'
import { ChevronRightIcon } from '../../../components/icons'

type CardHeaderProps = {
  title: string
  count?: number
  linkTo?: string
  linkLabel?: string
}

export function CardHeader({ title, count, linkTo, linkLabel }: CardHeaderProps) {
  return (
    <>
      <h2 className="flex items-center gap-2 text-base font-bold text-neutral-900">
        {title}
        {count !== undefined && count > 0 && (
          <span className="rounded-full bg-brand-600 px-2 py-0.5 text-xs font-bold text-white">{count}</span>
        )}
      </h2>
      {linkTo && (
        <Link
          to={linkTo}
          className="ml-auto inline-flex items-center gap-1 text-sm font-semibold text-brand-700 dark:text-brand-300 hover:text-brand-800 dark:hover:text-brand-200"
        >
          {linkLabel}
          <ChevronRightIcon className="size-4" />
        </Link>
      )}
    </>
  )
}
