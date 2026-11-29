import { useTranslation } from 'react-i18next'
import { MallIcon, PinIcon, PlusIcon, TrashIcon } from '../../../components/icons'
import { Field } from '../../../components/ui/Field'
import { inputStyles } from '../../../components/ui/fieldStyles'
import { SearchSelect } from '../../../components/ui/SearchSelect'
import { RowActionButton } from '../../../components/ui/Table'
import { useCityOptions } from '../../cities/hooks/useCities'
import { useMallOptions } from '../../malls/hooks/useMalls'
import { emptyLocation, type LocationFormValues } from '../shopForm'

type LocationFieldsProps = {
  locations: LocationFormValues[]
  onChange: (locations: LocationFormValues[]) => void
}

export function LocationFields({ locations, onChange }: LocationFieldsProps) {
  const { t } = useTranslation()
  const malls = useMallOptions()
  const cities = useCityOptions()

  const mallOptions = malls.data?.items.map((item) => ({ value: String(item.id), label: item.name_ru })) ?? []
  const cityOptions = cities.data?.items.map((city) => ({ value: String(city.id), label: city.name_ru })) ?? []

  function changeLocation(index: number, changes: Partial<LocationFormValues>) {
    onChange(locations.map((location, i) => (i === index ? { ...location, ...changes } : location)))
  }

  function removeLocation(index: number) {
    onChange(locations.filter((_, i) => i !== index))
  }

  return (
    <div className="space-y-3">
      {locations.map((location, index) => {
        const mall = malls.data?.items.find((item) => String(item.id) === location.mall_id)
        const Icon = location.mall_id ? MallIcon : PinIcon

        return (
          <div key={index} className="space-y-4 rounded-2xl bg-surface p-4">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm font-bold text-neutral-900">
                <span className="flex size-8 items-center justify-center rounded-xl bg-card text-brand-600 dark:text-brand-300">
                  <Icon className="size-4" />
                </span>
                {t('shops.location', { number: index + 1 })}
              </span>
              {locations.length > 1 && (
                <RowActionButton
                  label={t('shops.removeLocation')}
                  icon={TrashIcon}
                  tone="danger"
                  onClick={() => removeLocation(index)}
                />
              )}
            </div>

            <Field label={t('malls.mall')}>
              <SearchSelect
                options={mallOptions}
                value={location.mall_id}
                onChange={(mallId) => changeLocation(index, { mall_id: mallId, floor: '', row: '' })}
                placeholder={t('shops.findMall')}
                emptyOption={t('shops.noMall')}
              />
            </Field>

            {location.mall_id ? (
              <div className="grid gap-4 sm:grid-cols-2">
                {mall?.layout === 'rows' ? (
                  <Field label={t('shops.row')}>
                    <input
                      value={location.row}
                      onChange={(e) => changeLocation(index, { row: e.target.value })}
                      placeholder="14"
                      className={inputStyles}
                    />
                  </Field>
                ) : (
                  <Field label={t('shops.floor')}>
                    <input
                      type="number"
                      min={0}
                      max={500}
                      value={location.floor}
                      onChange={(e) => changeLocation(index, { floor: e.target.value })}
                      placeholder="2"
                      className={inputStyles}
                    />
                  </Field>
                )}
                <Field label={mall?.layout === 'rows' ? t('shops.stall') : t('shops.shopNumber')}>
                  <input
                    value={location.number}
                    onChange={(e) => changeLocation(index, { number: e.target.value })}
                    placeholder={mall?.layout === 'rows' ? '32' : '214'}
                    className={inputStyles}
                  />
                </Field>
              </div>
            ) : (
              <div className="space-y-4">
                <Field label={t('cities.city')}>
                  <SearchSelect
                    options={cityOptions}
                    value={location.city_id}
                    onChange={(cityId) => changeLocation(index, { city_id: cityId })}
                    placeholder={cities.isPending ? t('common.loading') : t('validation.chooseCity')}
                  />
                </Field>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label={t('shops.addressRu')}>
                    <input
                      value={location.address_ru}
                      onChange={(e) => changeLocation(index, { address_ru: e.target.value })}
                      placeholder="пр. Махтумкули, 77"
                      className={inputStyles}
                    />
                  </Field>
                  <Field label={t('shops.addressTk')}>
                    <input
                      value={location.address_tk}
                      onChange={(e) => changeLocation(index, { address_tk: e.target.value })}
                      className={inputStyles}
                    />
                  </Field>
                </div>
              </div>
            )}
          </div>
        )
      })}

      <button
        type="button"
        onClick={() => onChange([...locations, emptyLocation])}
        className="flex w-full items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-neutral-200 py-3 text-sm font-semibold text-neutral-600 transition hover:border-brand-300 hover:text-brand-700 dark:hover:text-brand-300"
      >
        <PlusIcon className="size-4" />
        {t('shops.addLocation')}
      </button>
    </div>
  )
}
