import { useId, useState, type KeyboardEvent } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { useDropdown } from '../../hooks/useDropdown'
import { cn } from '../../lib/cn'
import { CheckIcon, ChevronDownIcon } from '../icons'
import { dropdownOptionStyles, dropdownPanelStyles, dropdownTriggerStyles, type DropdownTone } from './dropdownStyles'

export type SelectOption = {
  value: string
  label: string
}

type SearchSelectProps = {
  options: SelectOption[]
  value: string
  onChange: (value: string) => void
  placeholder: string
  emptyOption?: string
  disabled?: boolean
  tone?: DropdownTone
}

export function SearchSelect({
  options,
  value,
  onChange,
  placeholder,
  emptyOption,
  disabled,
  tone = 'white',
}: SearchSelectProps) {
  const { t } = useTranslation()
  const listId = useId()
  const { triggerRef, panelRef, isOpen, position, open: openPanel, close: closePanel, scrollToOption } =
    useDropdown<HTMLInputElement>()
  const [query, setQuery] = useState('')
  const [activeIndex, setActiveIndex] = useState(0)

  const allOptions = emptyOption ? [{ value: '', label: emptyOption }, ...options] : options
  const selected = allOptions.find((option) => option.value === value)
  const search = query.trim().toLowerCase()
  const visibleOptions = search
    ? allOptions.filter((option) => option.label.toLowerCase().includes(search))
    : allOptions

  function openMenu() {
    setActiveIndex(0)
    openPanel()
  }

  function close() {
    closePanel()
    setQuery('')
  }

  function choose(option: SelectOption) {
    onChange(option.value)
    close()
  }

  function moveActive(step: number) {
    const index = Math.min(Math.max(activeIndex + step, 0), visibleOptions.length - 1)
    setActiveIndex(index)
    scrollToOption(index)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (isOpen) moveActive(event.key === 'ArrowDown' ? 1 : -1)
      else openMenu()
    } else if (event.key === 'Enter' && isOpen) {
      event.preventDefault()
      const option = visibleOptions[activeIndex]
      if (option) choose(option)
    } else if (event.key === 'Escape' && isOpen) {
      event.preventDefault()
      event.stopPropagation()
      close()
    }
  }

  return (
    <div className="relative">
      <input
        ref={triggerRef}
        role="combobox"
        aria-expanded={isOpen}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={isOpen ? `${listId}-${activeIndex}` : undefined}
        value={isOpen ? query : (selected?.label ?? '')}
        placeholder={selected?.label ?? placeholder}
        disabled={disabled}
        onFocus={openMenu}
        onClick={() => {
          if (!isOpen) openMenu()
        }}
        onBlur={close}
        onChange={(event) => {
          setQuery(event.target.value)
          setActiveIndex(0)
          if (!isOpen) openPanel()
        }}
        onKeyDown={handleKeyDown}
        className={cn(
          'h-11 w-full rounded-2xl pr-10 pl-4 text-sm font-medium text-neutral-900 transition outline-none placeholder:font-normal placeholder:text-neutral-500',
          'disabled:pointer-events-none disabled:opacity-60',
          dropdownTriggerStyles(tone, isOpen),
        )}
      />
      <ChevronDownIcon
        className={cn(
          'pointer-events-none absolute top-1/2 right-3.5 size-4 -translate-y-1/2 transition-transform duration-200',
          isOpen ? 'rotate-180 text-brand-600 dark:text-brand-300' : 'text-neutral-400',
        )}
      />

      {isOpen &&
        createPortal(
          <ul
            ref={panelRef}
            id={listId}
            role="listbox"
            style={position ?? undefined}
            className={dropdownPanelStyles}
          >
            {visibleOptions.length === 0 && (
              <li className="px-3 py-2.5 text-sm text-neutral-500">{t('common.nothingFound')}</li>
            )}
            {visibleOptions.map((option, index) => (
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
