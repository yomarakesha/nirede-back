import { useMutation } from '@tanstack/react-query'
import { uploadImage, uploadVideo } from '../api/uploadsApi'

export function useUploadImage() {
  return useMutation({
    mutationFn: (file: File) => uploadImage(file),
  })
}

/** Photos and videos for a gallery: each file goes to the matching endpoint. */
export function useUploadMedia() {
  return useMutation({
    mutationFn: (file: File) => (file.type.startsWith('video/') ? uploadVideo(file) : uploadImage(file)),
  })
}
