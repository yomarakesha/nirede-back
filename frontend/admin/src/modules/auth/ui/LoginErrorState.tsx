import type { TFunction } from 'i18next'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { ArrowLeftIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import type { LoginErrorKind } from '../loginError'
import { NoAccessIllustration, OfflineIllustration, WrongCodeIllustration } from './LoginErrorIllustrations'

type LoginErrorStateProps = {
  kind: LoginErrorKind
  phone: string
  attempts: number
  errorText: string
  isResending: boolean
  resendError: Error | null
  onRetry: (keepCode: boolean) => void
  onResend: () => void
  onChangeNumber: () => void
}

type ErrorContent = {
  illustration: ReactNode
  badge: string
  title: string
  text: string
}

function getContent(kind: LoginErrorKind, phone: string, attempts: number, t: TFunction): ErrorContent {
  if (kind === 'wrong-code') {
    const tooMany = attempts >= 2
    return {
      illustration: <WrongCodeIllustration />,
      badge: tooMany ? t('auth.error.attempt', { number: attempts }) : t('auth.error.wrongCode'),
      title: tooMany ? t('auth.error.codeExpiredTitle') : t('auth.error.wrongCodeTitle'),
      text: tooMany
        ? t('auth.error.codeExpiredText', { phone })
        : t('auth.error.wrongCodeText', { phone }),
    }
  }

  if (kind === 'not-admin') {
    return {
      illustration: <NoAccessIllustration />,
      badge: t('auth.error.noAccess'),
      title: t('auth.error.notAdminTitle'),
      text: t('auth.error.notAdminText', { phone }),
    }
  }

  if (kind === 'offline') {
    return {
      illustration: <OfflineIllustration />,
      badge: t('auth.error.offline'),
      title: t('auth.error.offlineTitle'),
      text: t('auth.error.offlineText'),
    }
  }

  return {
    illustration: <OfflineIllustration />,
    badge: t('auth.error.error'),
    title: t('auth.error.unknownTitle'),
    text: t('auth.error.unknownText'),
  }
}

export function LoginErrorState({
  kind,
  phone,
  attempts,
  errorText,
  isResending,
  resendError,
  onRetry,
  onResend,
  onChangeNumber,
}: LoginErrorStateProps) {
  const { t } = useTranslation()
  const content = getContent(kind, phone, attempts, t)
  const suggestNewCode = kind === 'wrong-code' && attempts >= 2

  return (
    <div className="mt-8">
      <div className="mx-auto max-w-72">{content.illustration}</div>

      <div role="alert" className="mt-6">
        <span className="inline-flex rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700 dark:text-rose-300">
          {content.badge}
        </span>
        <h1 className="mt-3 text-[28px] leading-tight font-bold tracking-tight text-neutral-900">{content.title}</h1>
        <p className="mt-2 text-neutral-500">{content.text}</p>
        {kind === 'unknown' && <p className="mt-2 text-xs text-neutral-400">{errorText}</p>}
      </div>

      {resendError && (
        <div className="mt-4">
          <ErrorMessage error={resendError} />
        </div>
      )}

      <div className="mt-8 space-y-3">
        {kind === 'wrong-code' && suggestNewCode && (
          <>
            <Button size="lg" className="w-full" loading={isResending} onClick={onResend}>
              {t('auth.error.sendNewCode')}
            </Button>
            <Button size="lg" variant="secondary" className="w-full" onClick={() => onRetry(false)}>
              {t('auth.error.enterAgain')}
            </Button>
          </>
        )}

        {kind === 'wrong-code' && !suggestNewCode && (
          <>
            <Button size="lg" className="w-full" onClick={() => onRetry(false)}>
              {t('auth.error.enterAgain')}
            </Button>
            <Button size="lg" variant="secondary" className="w-full" loading={isResending} onClick={onResend}>
              {t('auth.error.sendNewCode')}
            </Button>
          </>
        )}

        {kind === 'not-admin' && (
          <Button size="lg" className="w-full" onClick={onChangeNumber}>
            {t('auth.error.otherNumber')}
          </Button>
        )}

        {(kind === 'offline' || kind === 'unknown') && (
          <Button size="lg" className="w-full" onClick={() => onRetry(true)}>
            {t('auth.error.tryAgain')}
          </Button>
        )}
      </div>

      {kind !== 'not-admin' && (
        <button
          type="button"
          onClick={onChangeNumber}
          className="mt-6 inline-flex w-full items-center justify-center gap-1.5 text-sm font-medium text-neutral-500 hover:text-neutral-900"
        >
          <ArrowLeftIcon className="size-4" />
          {t('auth.changeNumber')}
        </button>
      )}
    </div>
  )
}
