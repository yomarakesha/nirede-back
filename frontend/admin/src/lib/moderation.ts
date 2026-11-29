import i18n from '../i18n'
import { askReason } from '../stores/dialog'
import type { ModerationStatus } from '../types/models'

export type StatusFilter = 'all' | ModerationStatus

export function getStatusFilterOptions(): { value: StatusFilter; label: string }[] {
  return [
    { value: 'pending', label: i18n.t('moderation.filterPending') },
    { value: 'approved', label: i18n.t('moderation.filterApproved') },
    { value: 'rejected', label: i18n.t('moderation.filterRejected') },
    { value: 'all', label: i18n.t('moderation.filterAll') },
  ]
}

export function toStatusParam(filter: StatusFilter) {
  return filter === 'all' ? undefined : filter
}

export function askRejectReason() {
  return askReason(i18n.t('moderation.rejectTitle'), i18n.t('moderation.rejectHint'))
}
