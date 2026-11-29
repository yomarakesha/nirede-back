import type { ModerationStatus } from './models'

export type ChangeEntityType = 'shop' | 'promotion'

export type ChangeRequest = {
  id: number
  entity_type: ChangeEntityType
  entity_id: number
  author_id: number
  payload: Record<string, unknown>
  status: ModerationStatus
  admin_comment: string | null
  reviewed_at: string | null
  created_at: string
  current: Record<string, unknown> | null
}
