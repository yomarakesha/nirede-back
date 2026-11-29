import { request } from '../../../lib/api'
import type { UploadedImage } from '../../../types/common'

export function uploadImage(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request<UploadedImage>('/admin/uploads', { method: 'POST', body: formData })
}
