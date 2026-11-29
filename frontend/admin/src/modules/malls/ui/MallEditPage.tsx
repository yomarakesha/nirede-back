import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router'
import { TrashIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { FormSkeleton } from '../../../components/ui/FormLayout'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Tabs } from '../../../components/ui/Tabs'
import { confirmAction } from '../../../stores/dialog'
import { useDeleteMall, useMall, useUpdateMall } from '../hooks/useMalls'
import { mallToFormValues } from '../mallForm'
import { MallFloorsSection } from './MallFloorsSection'
import { MallForm } from './MallForm'
import { MallPhotosSection } from './MallPhotosSection'

type MallTab = 'main' | 'photos' | 'floors'

export function MallEditPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const mallId = Number(useParams().id)
  const [tab, setTab] = useState<MallTab>('main')
  const { data: mall, isPending, error } = useMall(mallId)
  const updateMall = useUpdateMall(mallId)
  const deleteMall = useDeleteMall()

  async function handleDelete() {
    if (!mall) return
    const confirmed = await confirmAction({
      title: t('malls.deleteTitle'),
      message: t('form.deleteForever', { name: mall.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (confirmed) deleteMall.mutate(mall.id, { onSuccess: () => navigate('/malls') })
  }

  const tabs: { value: MallTab; label: string }[] = [
    { value: 'main', label: t('form.main') },
    { value: 'photos', label: t('form.photos') },
  ]
  if (mall?.layout === 'floors') tabs.push({ value: 'floors', label: t('malls.layoutFloors') })

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        breadcrumbs={[{ label: t('nav.malls'), to: '/malls' }, { label: mall?.name_ru ?? t('malls.mall') }]}
        title={mall?.name_ru ?? t('malls.mall')}
        description={mall?.address_ru}
        meta={mall && <ActiveBadge active={mall.is_active} />}
        actions={
          mall && (
            <Button variant="danger" onClick={handleDelete} loading={deleteMall.isPending}>
              <TrashIcon className="size-4" />
              {t('common.delete')}
            </Button>
          )
        }
      />

      {deleteMall.error && <ErrorMessage error={deleteMall.error} />}
      {isPending && <FormSkeleton />}
      {error && <ErrorMessage error={error} />}

      {mall && (
        <>
          <Tabs tabs={tabs} value={tab} onChange={setTab} />

          <div hidden={tab !== 'main'}>
            <MallForm
              key={mall.id}
              initialValues={mallToFormValues(mall)}
              submitLabel={t('common.save')}
              isSaving={updateMall.isPending}
              error={updateMall.error}
              onSubmit={(values) => updateMall.mutate(values, { onSuccess: () => navigate('/malls') })}
            />
          </div>
          <div hidden={tab !== 'photos'}>
            <MallPhotosSection mallId={mall.id} />
          </div>
          {mall.layout === 'floors' && (
            <div hidden={tab !== 'floors'}>
              <MallFloorsSection mallId={mall.id} />
            </div>
          )}
        </>
      )}
    </div>
  )
}
