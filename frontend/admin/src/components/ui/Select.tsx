import { useId, useState, type KeyboardEvent } from 'react'
import { createPortal } from 'react-dom'
import { useDropdown } from '../../hooks/useDropdown'
import { cn } from '../../lib/cn'
import { CheckIcon, ChevronDownIcon } from '../icons'
import { dropdownOptionStyles, dropdownPanelStyles, dropdownTriggerStyles, type DropdownTone } from './dropdownStyles'

type SelectOption<Value extends string> = {
  value: Value
  label: string
}

type SelectProps<Value extends string> = {
  options: SelectOption<Value>[]
  value: Value
  onChange: (value: Value) => void
  ariaLabel?: string
  tone?: DropdownTone
  size?: 'sm' | 'md' | 'lg'
  disabled?: boolean
  className?: string
}

const sizes = {
  sm: 'h-9 rounded-xl px-3',
  md: 'h-11 rounded-2xl px-4',
  lg: 'h-[52px] rounded-full px-5',
}

export function Select<Value extends string>({
  options,
  value,
  onChange,
  ariaLabel,
  tone = 'white',
  size = 'md',
  disabled,
  className,
}: SelectProps<Value>) {
  const listId = useId()
  const { triggerRef, panelRef, isOpen, position, open: openPanel, close: closePanel, scrollToOption } =
    useDropdown<HTMLButtonElement>()
  const [activeIndex, setActiveIndex] = useState(0)

  const selectedIndex = options.findIndex((option) => option.value === value)
  const selected = options[selectedIndex]

  function openMenu() {
    setActiveIndex(Math.max(selectedIndex, 0))
    openPanel()
  }

  function choose(option: SelectOption<Value>) {
    onChange(option.value)
    closePanel()
  }

  function moveActive(step: number) {
    const index = Math.min(Math.max(activeIndex + step, 0), options.length - 1)
    setActiveIndex(index)
    scrollToOption(index)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (isOpen) moveActive(event.key === 'ArrowDown' ? 1 : -1)
      else openMenu()
    } else if (event.key === 'Enter' && isOpen) {
      event.preventDefault()
      const option = options[activeIndex]
      if (option) choose(option)
    } else if (event.key === 'Escape' && isOpen) {
      event.preventDefault()
      event.stopPropagation()
      closePanel()
    }
  }

  return (
    <div className={cn('relative', className)}>
      <button
        ref={triggerRef}
        type="button"
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        aria-controls={listId}
        aria-activedescendant={isOpen ? `${listId}-${activeIndex}` : undefined}
        disabled={disabled}
        onClick={() => (isOpen ? closePanel() : openMenu())}
        onBlur={closePanel}
        onKeyDown={handleKeyDown}
        className={cn(
          'flex w-full items-center justify-between gap-2 text-left text-sm font-medium text-neutral-900 transition outline-none',
          'focus-visible:ring-2 focus-visible:ring-brand-600 dark:focus-visible:ring-brand-500 disabled:pointer-events-none disabled:opacity-60',
          sizes[size],
          dropdownTriggerStyles(tone, isOpen),
        )}
      >
        <span className="truncate">{selected?.label}</span>
        <ChevronDownIcon
          className={cn(
            'size-4 shrink-0 transition-transform duration-200',
            isOpen ? 'rotate-180 text-brand-600 dark:text-brand-300' : 'text-neutral-400',
          )}
        />
      </button>

      {isOpen &&
        createPortal(
          <ul
            ref={panelRef}
            id={listId}
            role="listbox"
            style={position ?? undefined}
            className={dropdownPanelStyles}
          >
            {options.map((option, index) => (
              <li
                key={option.value}
                id={`${listId}-${index}`}
                role="option"
                aria-selected={option.value === value}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => choose(option)}
                onMouseEnter={() => setActiveIndex(index)}
                className={dropdownOptionStyles(index === activeIndex, option.value === value)}
              >
                <span className="truncate">{option.label}</span>
                {option.value === value && <CheckIcon className="size-4 shrink-0" />}
              </li>
            ))}
          </ul>,
          document.body,
        )}
    </div>
  )
}
