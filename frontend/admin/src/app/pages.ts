import { lazy } from 'react'

export const CitiesPage = lazy(() =>
  import('../modules/cities/ui/CitiesPage').then((m) => ({ default: m.CitiesPage })),
)
export const CityCreatePage = lazy(() =>
  import('../modules/cities/ui/CityCreatePage').then((m) => ({ default: m.CityCreatePage })),
)
export const CityEditPage = lazy(() =>
  import('../modules/cities/ui/CityEditPage').then((m) => ({ default: m.CityEditPage })),
)

export const MallsPage = lazy(() =>
  import('../modules/malls/ui/MallsPage').then((m) => ({ default: m.MallsPage })),
)
export const MallCreatePage = lazy(() =>
  import('../modules/malls/ui/MallCreatePage').then((m) => ({ default: m.MallCreatePage })),
)
export const MallEditPage = lazy(() =>
  import('../modules/malls/ui/MallEditPage').then((m) => ({ default: m.MallEditPage })),
)

export const CategoriesPage = lazy(() =>
  import('../modules/categories/ui/CategoriesPage').then((m) => ({ default: m.CategoriesPage })),
)
export const CategoryCreatePage = lazy(() =>
  import('../modules/categories/ui/CategoryCreatePage').then((m) => ({ default: m.CategoryCreatePage })),
)
export const CategoryEditPage = lazy(() =>
  import('../modules/categories/ui/CategoryEditPage').then((m) => ({ default: m.CategoryEditPage })),
)

export const ShopsPage = lazy(() =>
  import('../modules/shops/ui/ShopsPage').then((m) => ({ default: m.ShopsPage })),
)
export const ShopCreatePage = lazy(() =>
  import('../modules/shops/ui/ShopCreatePage').then((m) => ({ default: m.ShopCreatePage })),
)
export const ShopEditPage = lazy(() =>
  import('../modules/shops/ui/ShopEditPage').then((m) => ({ default: m.ShopEditPage })),
)

export const PromotionsPage = lazy(() =>
  import('../modules/promotions/ui/PromotionsPage').then((m) => ({ default: m.PromotionsPage })),
)
export const PromotionCreatePage = lazy(() =>
  import('../modules/promotions/ui/PromotionCreatePage').then((m) => ({ default: m.PromotionCreatePage })),
)
export const PromotionEditPage = lazy(() =>
  import('../modules/promotions/ui/PromotionEditPage').then((m) => ({ default: m.PromotionEditPage })),
)

export const SellerApplicationsPage = lazy(() =>
  import('../modules/sellerApplications/ui/SellerApplicationsPage').then((m) => ({
    default: m.SellerApplicationsPage,
  })),
)
export const ChangeRequestsPage = lazy(() =>
  import('../modules/changeRequests/ui/ChangeRequestsPage').then((m) => ({ default: m.ChangeRequestsPage })),
)
export const UsersPage = lazy(() =>
  import('../modules/users/ui/UsersPage').then((m) => ({ default: m.UsersPage })),
)
