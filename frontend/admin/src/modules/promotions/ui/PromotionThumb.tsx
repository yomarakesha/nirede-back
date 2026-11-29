import type { Promotion } from '../../../types/promotion'

export function PromotionThumb({ promotion }: { promotion: Promotion }) {
  if (promotion.image_url) {
    return <img src={promotion.image_url} alt="" className="size-10 shrink-0 rounded-xl object-cover" />
  }

  return (
    <span className="flex h-10 min-w-10 shrink-0 items-center justify-center rounded-xl bg-brand-600 px-2 text-xs font-bold text-white">
      {promotion.badge}
    </span>
  )
}
