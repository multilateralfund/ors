import { useContext, useEffect, useMemo, useRef, useState } from 'react'

import HeaderTitle from '@ors/components/theme/Header/HeaderTitle'
import Loading from '@ors/components/theme/Loading/Loading'
import CustomLink from '@ors/components/ui/Link/Link'
import { PageHeading } from '@ors/components/ui/Heading/Heading'
import {
  RedirectBackButton,
  CreateButton,
  SubmitButton,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import PCRBulkExtractionModal from './PCRBulkExtractionModal'
import PCRFiltersSelectedOpts from './PCRFiltersSelectedOpts'
import PCRSubmissionLog from './PCRSubmissionLog'
import PCRStatusLegend from './PCRStatusLegend'
import PCRFilters from './PCRFilters'
import PCRTable from './PCRTable'
import { getPcrHiddenFilters } from '../utils'
import {
  PCRListingViewType,
  PCRFiltersViewType,
  PCRLogViewType,
} from '../interfaces'
import {
  initialFilters,
  PCR_LISTING_STORAGE_KEY,
  pcrStatusesByView,
  booleanFieldsOpts,
} from '../constants'
import { useGetPCRSubmissionLog } from '../hooks/useGetPCRSubmissionLog'
import { useGetPCRProjects } from '../hooks/useGetPCRProjects'
import { useGetPcrFilters } from '../hooks/useGetPcrFilters'
import { loadLocalStorage, updateLocalStorage } from '@ors/storage'
import { formatApiUrl, removeEmptyValues } from '@ors/helpers'

import { filter, includes, map, mapValues, omit, upperFirst } from 'lodash'
import { ToggleButtonGroup, ToggleButton, Tabs, Tab } from '@mui/material'

const listingViews: PCRListingViewType[] = ['projects', 'drafts', 'completed']
const logViews: { id: PCRLogViewType; label: string }[] = [
  { id: 'all', label: 'View all' },
  { id: 'drafts', label: 'Drafts' },
  { id: 'completed', label: 'Completed' },
]

const getLogStatusView = (logView: PCRLogViewType): PCRFiltersViewType =>
  logView === 'all' ? 'log' : logView

const getLogStatusKey = (logView: PCRLogViewType) => `log_${logView}`

const notStoredFilters = ['offset', 'limit', 'pcr_submitted']

const getPcrSubmittedOpt = (view: PCRListingViewType) =>
  view === 'projects' ? booleanFieldsOpts[1] : booleanFieldsOpts[0]

const getOrdering = (view: PCRFiltersViewType) =>
  view === 'projects'
    ? '-pcr_due'
    : view === 'log'
      ? '-created_at'
      : 'umbrella_code'

const isViewPcrStatus = (view: PCRFiltersViewType, status: string) =>
  includes(pcrStatusesByView[view], status)

const getPcrStatusParam = (
  view: PCRFiltersViewType,
  value: string | string[],
) => {
  if (view === 'projects') {
    return ''
  }

  const statuses = filter(
    Array.isArray(value) ? value : (value ?? '').split(','),
    (status) => isViewPcrStatus(view, status),
  )

  return (statuses.length > 0 ? statuses : pcrStatusesByView[view]).join(',')
}

const getParams = (
  filters: Record<string, any>,
  view: PCRFiltersViewType,
  statusView: PCRFiltersViewType = view,
) => {
  const hiddenFilters = getPcrHiddenFilters(view)

  const params: Record<string, any> = {
    ...mapValues(
      omit(filters, notStoredFilters) as Record<string, any>,
      (value: any, field: string) =>
        hiddenFilters.includes(field)
          ? ''
          : Array.isArray(value)
            ? value.map((item: any) => item.id).join(',')
            : value,
    ),
    ...initialFilters,
    pcr_submitted: view === 'log' ? '' : getPcrSubmittedOpt(view).id,
    ordering: getOrdering(view),
  }

  return {
    ...params,
    pcr_status: getPcrStatusParam(statusView, params.pcr_status),
  }
}

const keepViewPcrStatuses = (
  filters: Record<string, any>,
  view: PCRFiltersViewType,
) => ({
  ...filters,
  pcr_status: filter(filters.pcr_status, ({ id }) => isViewPcrStatus(view, id)),
})

const LOG_TAB = 1

const getInitialState = () => {
  const stored = loadLocalStorage(PCR_LISTING_STORAGE_KEY) ?? {}

  const view: PCRListingViewType = includes(listingViews, stored.view)
    ? stored.view
    : 'projects'
  const logView: PCRLogViewType = includes(map(logViews, 'id'), stored.logView)
    ? stored.logView
    : 'all'
  const logStatusView = getLogStatusView(logView)
  const pcrStatuses: Record<string, any[]> = stored.pcrStatuses ?? {}

  const storedFilters = {
    ...omit(stored.filters ?? {}, notStoredFilters),
    ...initialFilters,
    pcr_submitted: [getPcrSubmittedOpt(view)],
  }

  const isLogTab = stored.activeTab === LOG_TAB

  const submissionsFilters = keepViewPcrStatuses(
    isLogTab
      ? { ...storedFilters, pcr_status: pcrStatuses[view] ?? [] }
      : storedFilters,
    view,
  )
  const logFilters = keepViewPcrStatuses(
    isLogTab
      ? storedFilters
      : {
          ...storedFilters,
          pcr_status: pcrStatuses[getLogStatusKey(logView)] ?? [],
        },
    logStatusView,
  )

  return {
    view,
    activeTab: isLogTab ? LOG_TAB : 0,
    isLogTab,
    logView,
    pcrStatuses,
    filters: isLogTab ? logFilters : submissionsFilters,
    params: getParams(submissionsFilters, view),
    logParams: getParams(logFilters, 'log', logStatusView),
  }
}

const PCRListingWrapper = () => {
  const form = useRef<any>()

  const { canEditPCR } = useContext(PermissionsContext)

  const [initialState] = useState(getInitialState)
  const [activeTab, setActiveTab] = useState(initialState.activeTab)
  const [view, setView] = useState<PCRListingViewType>(initialState.view)
  const [logView, setLogView] = useState<PCRLogViewType>(initialState.logView)
  const [projectId, setProjectId] = useState<number | null>(null)
  const [pcrId, setPcrId] = useState<number | null>(null)
  const [pcrEditable, setPcrEditable] = useState(false)
  const [isBulkExtractionOpen, setIsBulkExtractionOpen] = useState(false)
  const [filters, setFilters] = useState(initialState.filters)
  const [pcrStatuses, setPcrStatuses] = useState(initialState.pcrStatuses)

  const key = useMemo(() => JSON.stringify(filters), [filters])

  useEffect(() => {
    updateLocalStorage(PCR_LISTING_STORAGE_KEY, {
      view,
      logView,
      activeTab,
      filters: omit(filters, notStoredFilters),
      pcrStatuses,
    })
  }, [view, logView, activeTab, filters, pcrStatuses])

  const pcrProjects = useGetPCRProjects(initialState.params)
  const { loading, setParams, params, count } = pcrProjects

  const submissionLog = useGetPCRSubmissionLog(
    initialState.logParams,
    initialState.isLogTab,
  )

  const isLogTab = activeTab === LOG_TAB
  const filtersView: PCRFiltersViewType = isLogTab ? 'log' : view
  const logStatusView = getLogStatusView(logView)
  const statusView = isLogTab ? logStatusView : view

  const exportLogUrl = formatApiUrl(
    `api/pcr-metaprojects/export_submission_log/?${new URLSearchParams(
      removeEmptyValues(omit(submissionLog.params, ['limit', 'offset'])),
    )}`,
  )

  const pcrFilters = useGetPcrFilters(
    initialState.isLogTab ? initialState.logParams : initialState.params,
  )
  const { data: filterOptions, setParams: setParamsFilters } = pcrFilters

  const fieldToOptionsMapping: Record<string, any[]> = {
    country: filterOptions?.country ?? [],
    lead_agency: filterOptions?.lead_agency ?? [],
    cluster: filterOptions?.cluster ?? [],
    project_type: filterOptions?.project_type ?? [],
    sector: filterOptions?.sector ?? [],
    category: filterOptions?.category ?? [],
    status: filterOptions?.status ?? [],
    pcr_status: filter(filterOptions?.pcr_status, ({ id }) =>
      isViewPcrStatus(statusView, id),
    ),
    pcr_due: filterOptions?.pcr_due ?? [],
    ad_hoc_pcr: filterOptions?.ad_hoc_pcr ?? [],
    pcr_submission_year: filterOptions?.pcr_submission_year ?? [],
  }

  const handleFilterChange = (newFilters: { [key: string]: any }) => {
    setFilters((filters) => ({ ...filters, ...newFilters }))
  }

  const handleParamsChange = (
    params: { [key: string]: any },
    crtView: PCRFiltersViewType = filtersView,
    crtStatusView: PCRFiltersViewType = crtView === 'log'
      ? logStatusView
      : crtView,
  ) => {
    const formattedParams =
      'pcr_status' in params
        ? {
            ...params,
            pcr_status: getPcrStatusParam(crtStatusView, params.pcr_status),
          }
        : params

    if (crtView === 'log') {
      submissionLog.setParams(formattedParams)
    } else {
      setParams(formattedParams)
    }
    setParamsFilters(formattedParams)
  }

  const filtersProps = {
    form,
    filters,
    fieldToOptionsMapping,
    handleFilterChange,
    handleParamsChange,
  }

  const handleChangeViewSelector = (value: PCRListingViewType) => {
    setView(value)
    setProjectId(null)
    setPcrId(null)
    setPcrEditable(false)

    const updatedPcrStatuses = {
      ...pcrStatuses,
      [view]: filters.pcr_status ?? [],
    }
    const viewFilters = keepViewPcrStatuses(
      { ...filters, pcr_status: updatedPcrStatuses[value] ?? [] },
      value,
    )

    setPcrStatuses(updatedPcrStatuses)

    handleFilterChange({
      pcr_submitted: [getPcrSubmittedOpt(value)],
      pcr_status: viewFilters.pcr_status,
    })
    handleParamsChange(getParams(viewFilters, value), value)
  }

  const handleChangeTab = (tab: number) => {
    const updatedPcrStatuses = {
      ...pcrStatuses,
      [isLogTab ? getLogStatusKey(logView) : view]: filters.pcr_status ?? [],
    }

    setPcrStatuses(updatedPcrStatuses)
    setActiveTab(tab)

    if (tab === LOG_TAB) {
      const viewFilters = keepViewPcrStatuses(
        {
          ...filters,
          pcr_status: updatedPcrStatuses[getLogStatusKey(logView)] ?? [],
        },
        logStatusView,
      )

      const logParams: Record<string, any> = getParams(
        viewFilters,
        'log',
        logStatusView,
      )

      handleFilterChange({ pcr_status: viewFilters.pcr_status })

      submissionLog.setApiSettings((prev) => ({
        ...prev,
        options: {
          ...prev.options,
          triggerIf: true,
          params: {
            ...logParams,
            ordering: prev.options?.params?.ordering ?? logParams.ordering,
          },
        },
      }))

      setParamsFilters(logParams)
    } else {
      const viewFilters = keepViewPcrStatuses(
        { ...filters, pcr_status: updatedPcrStatuses[view] ?? [] },
        view,
      )

      handleFilterChange({ pcr_status: viewFilters.pcr_status })
      handleParamsChange(getParams(viewFilters, view), view)
    }
  }

  const handleChangeLogView = (value: PCRLogViewType) => {
    const crtStatusView = getLogStatusView(value)

    const updatedPcrStatuses = {
      ...pcrStatuses,
      [getLogStatusKey(logView)]: filters.pcr_status ?? [],
    }
    const viewFilters = keepViewPcrStatuses(
      {
        ...filters,
        pcr_status: updatedPcrStatuses[getLogStatusKey(value)] ?? [],
      },
      crtStatusView,
    )

    setPcrStatuses(updatedPcrStatuses)
    setLogView(value)

    handleFilterChange({ pcr_status: viewFilters.pcr_status })
    handleParamsChange(
      {
        pcr_status: map(viewFilters.pcr_status, 'id').join(','),
        offset: 0,
      },
      'log',
      crtStatusView,
    )
  }

  return (
    <>
      <Loading
        className="!fixed bg-action-disabledBackground"
        active={loading}
      />
      <HeaderTitle>
        <div className="flex flex-wrap justify-between gap-3">
          <div>
            <RedirectBackButton />
            <PageHeading>Project Completion Reports</PageHeading>
          </div>
          <div className="ml-auto mt-auto flex flex-wrap items-center gap-3">
            {isLogTab ? (
              <CustomLink
                className="h-10 min-w-[6.25rem] text-nowrap px-4 py-2 text-lg uppercase"
                href={exportLogUrl}
                disabled={submissionLog.loading || !submissionLog.count}
                variant="contained"
                color="secondary"
                button
              >
                Export
              </CustomLink>
            ) : (
              <>
                {view !== 'projects' && (
                  <SubmitButton
                    title="Bulk extraction"
                    onSubmit={() => setIsBulkExtractionOpen(true)}
                    isDisabled={loading || !count}
                    className="!h-10 !text-lg"
                  />
                )}
                {view === 'projects' ? (
                  <CustomLink
                    className="h-10 min-w-[6.25rem] text-nowrap px-4 py-2 text-lg uppercase"
                    href={`/pcr/${projectId}/create`}
                    disabled={!canEditPCR || !projectId || !!pcrId}
                    variant="contained"
                    color="secondary"
                    button
                  >
                    Raise a PCR
                  </CustomLink>
                ) : (
                  <CreateButton
                    title="Edit PCR"
                    href={`/pcr/${projectId}/${pcrId}/edit`}
                    isDisabled={!pcrEditable || !projectId || !pcrId}
                    className="!mb-0"
                  />
                )}
              </>
            )}
          </div>
        </div>
      </HeaderTitle>
      {isBulkExtractionOpen && (
        <PCRBulkExtractionModal
          open={isBulkExtractionOpen}
          onClose={() => setIsBulkExtractionOpen(false)}
          params={params}
          pcrCount={count ?? 0}
        />
      )}
      <div className="flex flex-col gap-6" key={key}>
        <div className="flex flex-col gap-2.5">
          <div className="flex flex-col justify-between gap-4 md:flex-row">
            <PCRFilters {...filtersProps} view={filtersView} />
            {isLogTab ? (
              <ToggleButtonGroup
                aria-label="PCR submissions log view"
                className="shrink-0 self-start"
                value={logView}
                exclusive
                onChange={(_, value: PCRLogViewType | null) => {
                  if (value) {
                    handleChangeLogView(value)
                  }
                }}
              >
                {map(logViews, ({ id, label }) => (
                  <ToggleButton
                    key={id}
                    value={id}
                    className="h-[2.25rem] whitespace-nowrap rounded-none border-primary bg-white px-4 text-base normal-case tracking-wide text-primary first:rounded-l-lg last:rounded-r-lg"
                    classes={{ selected: '!bg-primary !text-mlfs-hlYellow' }}
                  >
                    {label}
                  </ToggleButton>
                ))}
              </ToggleButtonGroup>
            ) : (
              <ToggleButtonGroup
                aria-label="PCR listing view"
                className="shrink-0 self-start"
                value={view}
                exclusive
                onChange={(_, value: PCRListingViewType | null) => {
                  if (value) {
                    handleChangeViewSelector(value)
                  }
                }}
              >
                {map(listingViews, (crtView) => (
                  <ToggleButton
                    key={crtView}
                    value={crtView}
                    className="h-[2.25rem] whitespace-nowrap rounded-none border-primary bg-white px-4 text-base normal-case tracking-wide text-primary first:rounded-l-lg last:rounded-r-lg"
                    classes={{ selected: '!bg-primary !text-mlfs-hlYellow' }}
                  >
                    {upperFirst(crtView)}
                  </ToggleButton>
                ))}
              </ToggleButtonGroup>
            )}
          </div>
          <PCRFiltersSelectedOpts {...filtersProps} view={filtersView} />
        </div>
        <div>
          <div className="flex flex-col-reverse gap-2 border-0 border-b border-solid border-primary md:flex-row md:items-end md:justify-between">
            <Tabs
              aria-label="PCR listing tabs"
              className="sectionsTabs pcrTabs md:min-w-0 md:flex-1"
              variant="scrollable"
              scrollButtons="auto"
              allowScrollButtonsMobile
              TabIndicatorProps={{
                className: 'h-0',
                style: { transitionDuration: '150ms' },
              }}
              value={activeTab}
              onChange={(_, newValue) => handleChangeTab(newValue)}
            >
              {map(['Submissions', 'Submissions Log'], (label) => (
                <Tab key={label} aria-controls={label} label={label} />
              ))}
            </Tabs>
            {(isLogTab || view !== 'projects') && (
              <div className="pb-2 md:shrink-0">
                <PCRStatusLegend />
              </div>
            )}
          </div>
          {isLogTab ? (
            <PCRSubmissionLog submissionLog={submissionLog} />
          ) : (
            <PCRTable
              {...{
                pcrProjects,
                projectId,
                setProjectId,
                setPcrId,
                setPcrEditable,
                filters,
                view,
              }}
            />
          )}
        </div>
      </div>
    </>
  )
}

export default PCRListingWrapper
