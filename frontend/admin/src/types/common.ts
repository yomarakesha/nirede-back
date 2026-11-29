export type Page<T> = {
  items: T[]
  total: number
}

export type PageParams = {
  limit: number
  offset: number
}

export type UploadedImage = {
  path: string
  url: string
}
