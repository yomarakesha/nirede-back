import { useSyncExternalStore } from 'react'
import { useThemeStore } from '../stores/theme'

const darkQuery = window.matchMedia('(prefers-color-scheme: dark)')

function subscribeToSystemTheme(onChange: () => void) {
  darkQuery.addEventListener('change', onChange)
  return () => darkQuery.removeEventListener('change', onChange)
}

export function useTheme() {
  const theme = useThemeStore((state) => state.theme)
  const setTheme = useThemeStore((state) => state.setTheme)
  const systemIsDark = useSyncExternalStore(subscribeToSystemTheme, () => darkQuery.matches)

  const isDark = theme === 'dark' || (theme === 'system' && systemIsDark)

  function toggleTheme() {
    setTheme(isDark ? 'light' : 'dark')
  }

  return { isDark, toggleTheme }
}
