import { ReactNode, useContext, useRef, useState } from 'react'

import HeaderTitle from '@ors/components/theme/Header/HeaderTitle'
import Loading from '@ors/components/theme/Loading/Loading'
import CustomLink from '@ors/components/ui/Link/Link'
import { PageHeading } from '@ors/components/ui/Heading/Heading'
import {
  RedirectBackButton,
  SubmitButton,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import ManagePCRsFiltersSelectedOpts from './ManagePCRsFiltersSelectedOpts'
import ManagePCRsFilters from './ManagePCRsFilters'
import ManagePCRsTable from './ManagePCRsTable'
import PCRDueModal from './PCRDueModal'
import { initialFilters, borderedContainerClassname } from '../constants'
import {
  actionText,
  defaultFilters,
  projectsInitialParams,
  pcrDueInitialParams,
  selectedOptsFields,
} from './manageConstants'
import { useGetPCRProjects } from '../hooks/useGetPCRProjects'
import { useGetPcrFilters } from '../hooks/useGetPcrFilters'
import { api, formatApiUrl } from '@ors/helpers'

import { keyBy, keys, mapValues, omit, unionBy } from 'lodash'
import { enqueueSnackbar } from 'notistack'
import cx from 'classnames'

const ManagePCRsPanel = ({
  title,
  className,
  button,
  children,
}: {
  title: string
  className: string
  button: ReactNode
  children: ReactNode
}) => (
  <div
    className={cx(
      'w-full rounded-lg bg-white',
      borderedContainerClassname,
      className,
    )}
  >
    <div className="flex flex-wrap items-center justify-between gap-x-1 px-5 py-1">
      <h2>{title}</h2>
      {button}
    </div>
    {children}
  </div>
)

const ManagePCRsWrapper = () => {
  const form = useRef<HTMLFormElement>(null)
  const { isSuperuser } = useContext(PermissionsContext)

  const [selectedProjectIds, setSelectedProjectIds] = useState<number[]>([])
  const [action, setAction] = useState<keyof typeof actionText | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [filters, setFilters] = useState<Record<string, any>>(defaultFilters)

  const pcrProjects = useGetPCRProjects(projectsInitialParams)
  const pcrDueProjects = useGetPCRProjects(pcrDueInitialParams)

  const { data: filterOptions, setParams: setParamsFilters } = useGetPcrFilters(
    { ...projectsInitialParams, pcr_due_union: true },
  )

  const pcrDueExportUrl = formatApiUrl(
    'api/pcr-metaprojects/export_pcr_due/',
    omit(pcrDueProjects.params, keys(initialFilters)),
  )

  const mergeSelectedOptions = (field: string) =>
    unionBy(filterOptions?.[field] ?? [], filters[field] ?? [], 'id')

  const optionsByField = {
    ...mapValues(
      keyBy(selectedOptsFields),
      (field) => filterOptions?.[field] ?? [],
    ),
    category: mergeSelectedOptions('category'),
    completed_only: mergeSelectedOptions('completed_only'),
  }

  const handleFilterChange = (updatedFilters: Record<string, any>) => {
    setFilters((prev) => ({ ...prev, ...updatedFilters }))
  }

  const handleParamsChange = (params: Record<string, any>) => {
    pcrProjects.setParams(params)
    pcrDueProjects.setParams(params)
    setParamsFilters(params)
  }

  const filtersProps = {
    form,
    filters,
    optionsByField,
    handleFilterChange,
    handleParamsChange,
  }

  const resetData = () => {
    setSelectedProjectIds([])
    setAction(null)

    pcrProjects.refetch()
    pcrDueProjects.refetch()
  }

  const savePcrDue = async (
    data: Record<string, any>,
    successMessage: string,
    onSuccess: () => void,
    onError?: () => void,
  ) => {
    setIsLoading(true)

    try {
      await api('api/pcr-metaprojects/set_pcr_or_ad_hoc/', {
        data,
        method: 'POST',
      })

      enqueueSnackbar(successMessage, { variant: 'success' })
      onSuccess()
    } catch (e) {
      enqueueSnackbar('An error occurred. Please try again.', {
        variant: 'error',
      })
      onError?.()
    } finally {
      setIsLoading(false)
    }
  }

  const updatePcrDueProjects = (pcrDueDate: string) => {
    const isMarking = action === 'mark'
    const successMessage = isMarking
      ? 'Marked project(s) as PCR due.'
      : 'Removed PCR due status from project.'

    savePcrDue(
      {
        meta_projects: selectedProjectIds,
        pcr_due: isMarking,
        ...(isMarking && { pcr_due_date: pcrDueDate }),
      },
      successMessage,
      resetData,
    )
  }

  const updatePcrDueDate = (metaprojectId: number, date: string) =>
    savePcrDue(
      { meta_projects: [metaprojectId], pcr_due: true, pcr_due_date: date },
      'PCR due date updated.',
      pcrDueProjects.refetch,
      pcrDueProjects.refetch,
    )

  const unmarkProjects = (ids: number[]) => {
    setSelectedProjectIds(ids)
    setAction('unmark')
  }

  const closeModal = () => {
    if (action === 'unmark') {
      setSelectedProjectIds([])
    }

    setAction(null)
  }

  return (
    <>
      <Loading
        className="!fixed bg-action-disabledBackground"
        active={pcrProjects.loading || pcrDueProjects.loading}
      />
      <HeaderTitle>
        <div className="flex flex-wrap justify-between gap-3">
          <div>
            <RedirectBackButton />
            <PageHeading>Manage Project Completion Reports</PageHeading>
          </div>
          {isSuperuser && (
            <a
              className="ml-auto mt-auto flex h-10 items-center rounded-lg bg-primary px-3 font-medium uppercase text-mlfs-hlYellow no-underline"
              href={formatApiUrl(
                '/admin/core/projectpcrrequiredexclusionrule/',
              )}
              rel="noopener noreferrer"
              target="_blank"
            >
              PCR exclusion rules
            </a>
          )}
        </div>
      </HeaderTitle>
      <div key={JSON.stringify(filters)} className="flex flex-col gap-6">
        <div className="flex flex-col gap-2.5">
          <ManagePCRsFilters {...filtersProps} />
          <ManagePCRsFiltersSelectedOpts {...filtersProps} />
        </div>
        <div className="flex flex-col gap-4 md:gap-8 lg:flex-row">
          <ManagePCRsPanel
            title="Projects"
            className="lg:w-[60%]"
            button={
              <SubmitButton
                title="Mark as PCR due"
                className="!h-8"
                isDisabled={
                  action === 'unmark' || selectedProjectIds.length === 0
                }
                onSubmit={() => setAction('mark')}
              />
            }
          >
            <ManagePCRsTable
              type="not-due"
              {...{
                pcrProjects,
                selectedProjectIds,
                setSelectedProjectIds,
              }}
            />
          </ManagePCRsPanel>
          <ManagePCRsPanel
            title="PCR due"
            className="lg:w-[40%]"
            button={
              <CustomLink
                className="!h-8 px-3 py-1 uppercase"
                href={pcrDueExportUrl}
                variant="contained"
                color="secondary"
                size="large"
                download
                button
              >
                Export
              </CustomLink>
            }
          >
            <ManagePCRsTable
              type="due"
              pcrProjects={pcrDueProjects}
              {...{ unmarkProjects, updatePcrDueDate }}
            />
          </ManagePCRsPanel>
        </div>
      </div>
      {action && (
        <PCRDueModal
          {...{ action, isLoading }}
          onConfirm={updatePcrDueProjects}
          onClose={closeModal}
        />
      )}
    </>
  )
}

export default ManagePCRsWrapper
