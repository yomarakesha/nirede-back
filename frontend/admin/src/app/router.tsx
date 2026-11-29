import { createBrowserRouter } from 'react-router'
import { AppLayout } from '../components/layout/AppLayout'
import { LoginPage } from '../modules/auth/ui/LoginPage'
import { RequireAuth } from '../modules/auth/ui/RequireAuth'
import { HomePage } from '../modules/dashboard/ui/HomePage'
import { ErrorPage } from '../modules/errors/ui/ErrorPage'
import { NotFoundPage } from '../modules/errors/ui/NotFoundPage'
import {
  CategoriesPage,
  CategoryCreatePage,
  CategoryEditPage,
  ChangeRequestsPage,
  CitiesPage,
  CityCreatePage,
  CityEditPage,
  MallCreatePage,
  MallEditPage,
  MallsPage,
  PromotionCreatePage,
  PromotionEditPage,
  PromotionsPage,
  SellerApplicationsPage,
  ShopCreatePage,
  ShopEditPage,
  ShopsPage,
  UsersPage,
} from './pages'

export const router = createBrowserRouter([
  { path: '/login', Component: LoginPage, errorElement: <ErrorPage fullScreen /> },
  {
    Component: RequireAuth,
    errorElement: <ErrorPage fullScreen />,
    children: [
      {
        path: '/',
        Component: AppLayout,
        children: [
          {
            errorElement: <ErrorPage />,
            children: [
              { index: true, Component: HomePage },

              { path: 'cities', Component: CitiesPage },
              { path: 'cities/new', Component: CityCreatePage },
              { path: 'cities/:id', Component: CityEditPage },

              { path: 'malls', Component: MallsPage },
              { path: 'malls/new', Component: MallCreatePage },
              { path: 'malls/:id', Component: MallEditPage },

              { path: 'categories', Component: CategoriesPage },
              { path: 'categories/new', Component: CategoryCreatePage },
              { path: 'categories/:id', Component: CategoryEditPage },

              { path: 'shops', Component: ShopsPage },
              { path: 'shops/new', Component: ShopCreatePage },
              { path: 'shops/:id', Component: ShopEditPage },

              { path: 'promotions', Component: PromotionsPage },
              { path: 'promotions/new', Component: PromotionCreatePage },
              { path: 'promotions/:id', Component: PromotionEditPage },

              { path: 'seller-applications', Component: SellerApplicationsPage },
              { path: 'change-requests', Component: ChangeRequestsPage },
              { path: 'users', Component: UsersPage },

              { path: '*', Component: NotFoundPage },
            ],
          },
        ],
      },
    ],
  },
])
