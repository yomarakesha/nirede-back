import { useEffect } from 'react'
import { RouterProvider } from 'react-router'
import { router } from './app/router'
import { DialogHost } from './components/ui/DialogHost'
import { Toaster } from './components/ui/Toaster'
import { useTheme } from './hooks/useTheme'

export default function App() {
  const { isDark } = useTheme()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDark)
  }, [isDark])

  return (
    <>
      <RouterProvider router={router} />
      <DialogHost />
      <Toaster />
    </>
  )
}
