import { useState, type ComponentType, type SubmitEvent } from 'react'
import { Trans, useTranslation } from 'react-i18next'
import { Navigate } from 'react-router'
import { z } from 'zod'
import {
  ArrowLeftIcon,
  MallIcon,
  PercentIcon,
  PinIcon,
  ShopIcon,
  StarIcon,
  TagIcon,
  type IconProps,
} from '../../../components/icons'
import { Logo } from '../../../components/Logo'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { Segmented } from '../../../components/ui/Segmented'
import { getLanguage, languages } from '../../../i18n'
import { cn } from '../../../lib/cn'
import { message } from '../../../lib/validation'
import { useAuthStore } from '../../../stores/auth'
import { showToast } from '../../../stores/toast'
import { useRequestOtp, useVerifyOtp } from '../hooks/useAuth'
import { getLoginErrorKind } from '../loginError'
import { LoginErrorState } from './LoginErrorState'

const phoneSchema = z.string().regex(/^\d{8}$/, message('auth.phoneTooShort'))
const codeSchema = z.string().regex(/^\d{4,6}$/, message('auth.codeFormat'))

type Step = 'phone' | 'code'
type Bubble = {
  icon: ComponentType<IconProps>
  className: string
}

const bubbles: Bubble[] = [
  { icon: ShopIcon, className: 'top-[22%] right-[10%] size-20 lg:top-[14%] lg:right-[14%] lg:size-28' },
  { icon: TagIcon, className: 'top-[52%] right-[36%] size-14 lg:top-[38%] lg:right-[42%] lg:size-20' },
  { icon: PercentIcon, className: 'top-[34%] left-[8%] size-16 lg:top-[24%] lg:left-[14%] lg:size-24' },
  { icon: MallIcon, className: 'hidden lg:flex lg:top-[46%] lg:right-[8%] lg:size-24' },
  { icon: StarIcon, className: 'top-[16%] left-[44%] size-12 lg:top-[10%] lg:left-[46%] lg:size-16' },
  { icon: PinIcon, className: 'hidden lg:flex lg:top-[52%] lg:left-[6%] lg:size-16' },
]

function formatPhone(digits: string) {
  return `+993 ${digits.slice(0, 2)} ${digits.slice(2)}`
}

function fieldBox(hasError: boolean) {
  return cn(
    'flex h-[54px] items-center rounded-2xl transition',
    hasError
      ? 'bg-card ring-2 ring-rose-500'
      : 'bg-surface focus-within:bg-card focus-within:ring-2 focus-within:ring-brand-600 dark:focus-within:ring-brand-500',
  )
}

export function LoginPage() {
  const { t, i18n } = useTranslation()
  const isSignedIn = useAuthStore((state) => state.accessToken !== null)
  const requestOtp = useRequestOtp()
  const verifyOtp = useVerifyOtp()

  const [step, setStep] = useState<Step>('phone')
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [wrongAttempts, setWrongAttempts] = useState(0)

  if (isSignedIn) return <Navigate to="/" replace />

  const fullPhone = `+993${phone}`

  function handlePhoneSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const result = phoneSchema.safeParse(phone)
    if (!result.success) {
      setError(result.error.issues[0]?.message ?? t('auth.checkPhone'))
      return
    }
    setError(null)
    requestOtp.mutate(fullPhone, { onSuccess: () => setStep('code') })
  }

  function handleCodeSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const result = codeSchema.safeParse(code)
    if (!result.success) {
      setError(result.error.issues[0]?.message ?? t('auth.checkCode'))
      return
    }
    setError(null)
    verifyOtp.mutate(
      { phone: fullPhone, code },
      {
        onError: (verifyError) => {
          if (getLoginErrorKind(verifyError) === 'wrong-code') setWrongAttempts((count) => count + 1)
        },
      },
    )
  }

  function backToPhone() {
    setStep('phone')
    setCode('')
    setError(null)
    setWrongAttempts(0)
    requestOtp.reset()
    verifyOtp.reset()
  }

  function retryCode(keepCode: boolean) {
    verifyOtp.reset()
    if (!keepCode) setCode('')
  }

  function resendCode() {
    requestOtp.mutate(fullPhone, {
      onSuccess: () => {
        verifyOtp.reset()
        setCode('')
        setWrongAttempts(0)
        showToast(t('auth.newCodeSent', { phone: formatPhone(phone) }))
      },
    })
  }

  return (
    <div className="flex min-h-svh flex-col bg-brand-600 lg:flex-row">
      <section className="relative h-[36svh] min-h-60 shrink-0 overflow-hidden px-6 pt-8 text-white lg:flex lg:h-auto lg:min-h-svh lg:flex-1 lg:flex-col lg:p-12">
        <div className="absolute -top-24 -left-24 size-80 rounded-full bg-white/5" />
        <div className="absolute -right-32 -bottom-32 size-[26rem] rounded-full bg-white/5" />

        {bubbles.map(({ icon: Icon, className }, index) => (
          <span
            key={index}
            className={cn(
              'absolute flex items-center justify-center rounded-full bg-white text-brand-600 shadow-xl shadow-brand-900/25',
              className,
            )}
            aria-hidden="true"
          >
            <Icon className="size-[45%]" />
          </span>
        ))}

        <div className="relative">
          <Logo tone="light" />
        </div>

        <div className="relative mt-auto hidden max-w-lg lg:block">
          <h2 className="text-4xl leading-tight font-bold tracking-tight">
            {t('auth.heroTitle')}
          </h2>
          <p className="mt-4 text-lg text-white/80">
            {t('auth.heroText')}
          </p>
        </div>
      </section>

      <main className="relative -mt-8 flex flex-1 justify-center rounded-t-[32px] bg-card px-6 pt-6 pb-10 lg:mt-0 lg:-ml-8 lg:w-[540px] lg:flex-none lg:items-center lg:rounded-tr-none lg:rounded-bl-[32px] lg:px-16 lg:py-12">
        <div className="w-full max-w-sm">
          <Segmented
            label={t('layout.language')}
            options={languages}
            value={getLanguage()}
            onChange={(language) => i18n.changeLanguage(language)}
          />

          {step === 'phone' ? (
            <>
              <h1 className="mt-8 text-[28px] leading-tight font-bold tracking-tight text-neutral-900">
                {t('auth.title')}
              </h1>
              <p className="mt-2 text-neutral-500">{t('auth.phoneHint')}</p>

              <form onSubmit={handlePhoneSubmit} className="mt-8 space-y-6" noValidate>
                <div>
                  <label htmlFor="phone" className="mb-2 block text-sm font-semibold text-neutral-700">
                    {t('auth.phoneLabel')}
                  </label>
                  <div className={fieldBox(!!error)}>
                    <span className="pl-4 font-semibold text-neutral-500">+993</span>
                    <input
                      id="phone"
                      type="tel"
                      inputMode="numeric"
                      autoComplete="tel-national"
                      placeholder="65 12 34 56"
                      autoFocus
                      value={phone}
                      onChange={(e) => {
                        setPhone(e.target.value.replace(/\D/g, '').slice(0, 8))
                        setError(null)
                      }}
                      aria-invalid={!!error}
                      aria-describedby={error ? 'phone-error' : undefined}
                      className="h-full w-full bg-transparent px-3 text-base outline-none placeholder:text-neutral-400"
                    />
                  </div>
                  {error && (
                    <p id="phone-error" className="mt-2 text-sm font-medium text-rose-600 dark:text-rose-300">
                      {error}
                    </p>
                  )}
                </div>

                {requestOtp.error && <ErrorMessage error={requestOtp.error} />}

                <Button type="submit" size="lg" className="w-full" loading={requestOtp.isPending}>
                  {t('auth.getCode')}
                </Button>
              </form>
            </>
          ) : verifyOtp.error ? (
            <LoginErrorState
              kind={getLoginErrorKind(verifyOtp.error)}
              phone={formatPhone(phone)}
              attempts={wrongAttempts}
              errorText={verifyOtp.error.message}
              isResending={requestOtp.isPending}
              resendError={requestOtp.error}
              onRetry={retryCode}
              onResend={resendCode}
              onChangeNumber={backToPhone}
            />
          ) : (
            <>
              <button
                type="button"
                onClick={backToPhone}
                className="mt-8 inline-flex items-center gap-1.5 text-sm font-medium text-neutral-500 hover:text-neutral-900"
              >
                <ArrowLeftIcon className="size-4" />
                {t('auth.changeNumber')}
              </button>

              <h1 className="mt-4 text-[28px] leading-tight font-bold tracking-tight text-neutral-900">{t('auth.codeTitle')}</h1>
              <p className="mt-2 text-neutral-500">
                <Trans
                  i18nKey="auth.codeSent"
                  values={{ phone: formatPhone(phone) }}
                  components={{ bold: <span className="font-semibold text-neutral-900" /> }}
                />
              </p>

              <form onSubmit={handleCodeSubmit} className="mt-8 space-y-6" noValidate>
                <div>
                  <label htmlFor="code" className="mb-2 block text-sm font-semibold text-neutral-700">
                    {t('auth.codeLabel')}
                  </label>
                  <div className={fieldBox(!!error)}>
                    <input
                      id="code"
                      type="text"
                      inputMode="numeric"
                      autoComplete="one-time-code"
                      placeholder="••••••"
                      autoFocus
                      value={code}
                      onChange={(e) => {
                        setCode(e.target.value.replace(/\D/g, '').slice(0, 6))
                        setError(null)
                      }}
                      aria-invalid={!!error}
                      aria-describedby={error ? 'code-error' : undefined}
                      className="h-full w-full bg-transparent px-4 text-center text-xl font-semibold tracking-[0.5em] outline-none placeholder:text-neutral-300"
                    />
                  </div>
                  {error && (
                    <p id="code-error" className="mt-2 text-sm font-medium text-rose-600 dark:text-rose-300">
                      {error}
                    </p>
                  )}
                </div>

                {requestOtp.error && <ErrorMessage error={requestOtp.error} />}

                <Button type="submit" size="lg" className="w-full" loading={verifyOtp.isPending}>
                  {t('auth.signIn')}
                </Button>
              </form>

              <p className="mt-6 text-center text-sm text-neutral-500">
                {t('auth.noCode')}{' '}
                <button
                  type="button"
                  disabled={requestOtp.isPending}
                  onClick={resendCode}
                  className="font-semibold text-brand-600 dark:text-brand-300 hover:text-brand-700 dark:hover:text-brand-200 disabled:opacity-50"
                >
                  {requestOtp.isPending ? t('auth.sending') : t('auth.resend')}
                </button>
              </p>
            </>
          )}

          <p className="mt-10 text-center text-xs text-neutral-400">{t('auth.adminsOnly')}</p>
        </div>
      </main>
    </div>
  )
}
