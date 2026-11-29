import { useEffect } from 'react'
import { useBlocker } from 'react-router'
import i18n from '../i18n'
import { confirmAction } from '../stores/dialog'

export function useUnsavedChangesWarning(hasChanges: boolean) {
  const blocker = useBlocker(hasChanges)

  useEffect(() => {
    if (blocker.state !== 'blocked') return
    const { proceed, reset } = blocker

    confirmAction({
      title: i18n.t('unsaved.title'),
      message: i18n.t('unsaved.message'),
      confirmLabel: i18n.t('unsaved.confirm'),
      danger: true,
    }).then((leave) => (leave ? proceed() : reset()))
  }, [blocker])

  useEffect(() => {
    if (!hasChanges) return

    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [hasChanges])
}
