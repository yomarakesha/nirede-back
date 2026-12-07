import { request } from '../../../lib/api'
import type { UploadedImage } from '../../../types/common'

export function uploadImage(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request<UploadedImage>('/admin/uploads', { method: 'POST', body: formData })
}

export function uploadVideo(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request<UploadedImage>('/admin/uploads/video', { method: 'POST', body: formData })
}

const videoExtensions = ['.mp4', '.webm', '.mov']

// The API tells gallery videos from photos by the file extension.
export function isVideoPath(path: string) {
  const lower = path.toLowerCase()
  return videoExtensions.some((extension) => lower.endsWith(extension))
}
