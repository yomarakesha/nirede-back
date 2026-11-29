import { useEffect, useRef, useState, type CSSProperties } from 'react'

const GAP = 8
const PANEL_HEIGHT = 288

export function useDropdown<Trigger extends HTMLElement>() {
  const triggerRef = useRef<Trigger>(null)
  const panelRef = useRef<HTMLUListElement>(null)
  const [position, setPosition] = useState<CSSProperties | null>(null)
  const isOpen = position !== null

  function open() {
    const rect = triggerRef.current?.getBoundingClientRect()
    if (!rect) return

    const spaceBelow = window.innerHeight - rect.bottom
    const openUpwards = spaceBelow < PANEL_HEIGHT && rect.top > spaceBelow

    setPosition({
      position: 'fixed',
      left: rect.left,
      minWidth: rect.width,
      ...(openUpwards ? { bottom: window.innerHeight - rect.top + GAP } : { top: rect.bottom + GAP }),
    })
  }

  function close() {
    setPosition(null)
  }

  function scrollToOption(index: number) {
    panelRef.current?.children[index]?.scrollIntoView({ block: 'nearest' })
  }

  useEffect(() => {
    if (!isOpen) return

    const closeOnPageScroll = (event: Event) => {
      if (!panelRef.current?.contains(event.target as Node)) setPosition(null)
    }
    const closeOnResize = () => setPosition(null)

    window.addEventListener('scroll', closeOnPageScroll, true)
    window.addEventListener('resize', closeOnResize)
    return () => {
      window.removeEventListener('scroll', closeOnPageScroll, true)
      window.removeEventListener('resize', closeOnResize)
    }
  }, [isOpen])

  return { triggerRef, panelRef, isOpen, position, open, close, scrollToOption }
}
