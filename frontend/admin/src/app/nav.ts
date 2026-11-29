import type { ComponentType } from 'react'
import type { TranslationKey } from '../i18n'
import {
  CityIcon,
  ClipboardIcon,
  DashboardIcon,
  EditIcon,
  MallIcon,
  PercentIcon,
  ShopIcon,
  TagIcon,
  UsersIcon,
  type IconProps,
} from '../components/icons'

export type NavItem = {
  to: string
  label: TranslationKey
  icon: ComponentType<IconProps>
}

export type NavSection = {
  title: TranslationKey
  items: NavItem[]
}

export const navSections: NavSection[] = [
  {
    title: 'nav.overview',
    items: [{ to: '/', label: 'nav.home', icon: DashboardIcon }],
  },
  {
    title: 'nav.catalog',
    items: [
      { to: '/cities', label: 'nav.cities', icon: CityIcon },
      { to: '/malls', label: 'nav.malls', icon: MallIcon },
      { to: '/categories', label: 'nav.categories', icon: TagIcon },
      { to: '/shops', label: 'nav.shops', icon: ShopIcon },
    ],
  },
  {
    title: 'nav.moderation',
    items: [
      { to: '/promotions', label: 'nav.promotions', icon: PercentIcon },
      { to: '/seller-applications', label: 'nav.sellerApplications', icon: ClipboardIcon },
      { to: '/change-requests', label: 'nav.changeRequests', icon: EditIcon },
    ],
  },
  {
    title: 'nav.access',
    items: [{ to: '/users', label: 'nav.users', icon: UsersIcon }],
  },
]
