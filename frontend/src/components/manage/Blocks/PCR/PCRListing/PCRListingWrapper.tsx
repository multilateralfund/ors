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
import LastTrancheIndicatorsModal from '../PCRCreate/LastTrancheIndicatorsModal'
import PCRBulkExtractionModal from './PCRBulkExtractionModal'
import PCRFiltersSelectedOpts from './PCRFiltersSelectedOpts'
import PCRFilters from './PCRFilters'
import PCRTable from './PCRTable'
import PCRSubmissionLog from './PCRSubmissionLog'
import PCRStatusLegend from './PCRStatusLegend'
import {
  PCRListingViewType,
  PCRFiltersViewType,
  PCRLogViewType,
  PCRLastTrancheErrorType,
} from '../interfaces'
import { getPcrHiddenFilters, getLastTrancheError } from '../utils'
import {
  initialFilters,
  PCR_LISTING_STORAGE_KEY,
  pcrStatusesByView,
  booleanFieldsOpts,
} from '../constants'
import { useGetPCRProjects } from '../hooks/useGetPCRProjects'
import { useGetPcrFilters } from '../hooks/useGetPcrFilters'
import { useGetPCRSubmissionLog } from '../hooks/useGetPCRSubmissionLog'
import { loadLocalStorage, updateLocalStorage } from '@ors/storage'
import { formatApiUrl, removeEmptyValues } from '@ors/helpers'

import { filter, includes, map, mapValues, omit, upperFirst } from 'lodash'
import { useLocation } from 'wouter'
import {
  ToggleButtonGroup,
  ToggleButton,
  CircularProgress,
  Tabs,
  Tab,
} from '@mui/material'

const views: PCRListingViewType[] = ['projects', 'drafts', 'completed']

// The log views only filter the events by the current PCR status
const logViews: { id: PCRLogViewType; label: string }[] = [
  { id: 'all', label: 'View all' },
  { id: 'drafts', label: 'Drafts' },
  { id: 'completed', label: 'Completed' },
]

const getLogStatusView = (logView: PCRLogViewType): PCRFiltersViewType =>
  logView === 'all' ? 'log' : logView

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
    // The log lists the events of all the PCRs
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

const getInitialState = () => {
  const stored = loadLocalStorage(PCR_LISTING_STORAGE_KEY) ?? {}

  const view: PCRListingViewType = includes(views, stored.view)
    ? stored.view
    : 'projects'

  const filters = keepViewPcrStatuses(
    {
      ...omit(stored.filters ?? {}, notStoredFilters),
      ...initialFilters,
      pcr_submitted: [getPcrSubmittedOpt(view)],
    },
    view,
  )

  return {
    view,
    filters,
    params: getParams(filters, view),
    pcrStatuses: stored.pcrStatuses ?? {},
  }
}

const PCRListingWrapper = () => {
  const form = useRef<any>()
  const [_, setLocation] = useLocation()

  const { canEditPCR } = useContext(PermissionsContext)

  const [initialState] = useState(getInitialState)
  const [view, setView] = useState<PCRListingViewType>(initialState.view)
  const [activeTab, setActiveTab] = useState(0)
  const [logView, setLogView] = useState<PCRLogViewType>('all')
  const [projectId, setProjectId] = useState<number | null>(null)
  const [pcrId, setPcrId] = useState<number | null>(null)
  const [pcrEditable, setPcrEditable] = useState(false)
  const [isBulkExtractionOpen, setIsBulkExtractionOpen] = useState(false)
  const [isCheckingPcr, setIsCheckingPcr] = useState(false)
  const [lastTrancheError, setLastTrancheError] =
    useState<PCRLastTrancheErrorType | null>(null)
  const [filters, setFilters] = useState(initialState.filters)
  const [pcrStatuses, setPcrStatuses] = useState(initialState.pcrStatuses)

  const key = useMemo(() => JSON.stringify(filters), [filters])

  useEffect(() => {
    updateLocalStorage(PCR_LISTING_STORAGE_KEY, {
      view,
      filters: omit(filters, notStoredFilters),
      pcrStatuses,
    })
  }, [view, filters, pcrStatuses])

  const pcrProjects = useGetPCRProjects(initialState.params)
  const { loading, setParams, params, count } = pcrProjects

  const pcrFilters = useGetPcrFilters(initialState.params)
  const { data: filterOptions, setParams: setParamsFilters } = pcrFilters

  const logApi = useGetPCRSubmissionLog(getParams(initialState.filters, 'log'))

  const isLogTab = activeTab === 1
  const filtersView: PCRFiltersViewType = isLogTab ? 'log' : view
  const logStatusView = getLogStatusView(logView)
  // The PCR statuses that can be filtered in the opened tab/view
  const statusView = isLogTab ? logStatusView : view

  const exportLogUrl = formatApiUrl(
    `api/pcr-metaprojects/export_submission_log/?${new URLSearchParams(
      removeEmptyValues(omit(logApi.params, ['limit', 'offset'])),
    )}`,
  )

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
      logApi.setParams(formattedParams)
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

  const raisePCR = async () => {
    setIsCheckingPcr(true)

    try {
      const response = await fetch(
        formatApiUrl(
          `api/project-completion-reports/create/?meta_project_id=${projectId}`,
        ),
        { credentials: 'include' },
      )

      const data = await response.json().catch(() => null)
      const error = response.ok ? null : getLastTrancheError(data)

      if (error) {
        setLastTrancheError(error)
        return
      }
    } catch {
    } finally {
      setIsCheckingPcr(false)
    }

    setLocation(`/pcr/${projectId}/create`)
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

  // The filters are kept between the tabs, so the data of the opened tab is
  // refreshed with them
  const handleChangeTab = (tab: number) => {
    setActiveTab(tab)

    if (tab === 1) {
      const viewFilters = keepViewPcrStatuses(filters, logStatusView)
      const logParams: Record<string, any> = getParams(
        viewFilters,
        'log',
        logStatusView,
      )

      handleFilterChange({ pcr_status: viewFilters.pcr_status })

      logApi.setApiSettings((prev) => ({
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
      const viewFilters = keepViewPcrStatuses(filters, view)

      handleFilterChange({ pcr_status: viewFilters.pcr_status })
      handleParamsChange(getParams(viewFilters, view), view)
    }
  }

  const handleChangeLogView = (value: PCRLogViewType) => {
    const crtStatusView = getLogStatusView(value)
    const viewFilters = keepViewPcrStatuses(filters, crtStatusView)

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
                disabled={logApi.loading || !logApi.count}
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
                    href={null}
                    onClick={raisePCR}
                    disabled={
                      !canEditPCR || !projectId || !!pcrId || isCheckingPcr
                    }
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
                {isCheckingPcr && (
                  <CircularProgress
                    color="inherit"
                    size="30px"
                    className="ml-1.5"
                  />
                )}
              </>
            )}
          </div>
        </div>
      </HeaderTitle>
      {lastTrancheError && (
        <LastTrancheIndicatorsModal
          lastTrancheError={lastTrancheError}
          onClose={() => setLastTrancheError(null)}
        />
      )}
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
                {map(views, (crtView) => (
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
          <div className="flex flex-wrap items-end justify-between gap-2 border-0 border-b border-solid border-primary">
            <Tabs
              aria-label="PCR listing tabs"
              value={activeTab}
              variant="scrollable"
              scrollButtons="auto"
              TabIndicatorProps={{
                className: 'h-0',
                style: { transitionDuration: '150ms' },
              }}
              onChange={(_, newValue) => handleChangeTab(newValue)}
              allowScrollButtonsMobile
            >
              {map(['Submissions', 'Submissions Log'], (label) => (
                <Tab
                  key={label}
                  className="rounded-b-none px-3 py-2"
                  label={label}
                  classes={{
                    selected:
                      'bg-primary text-mlfs-hlYellow px-3 py-2 rounded-b-none',
                  }}
                />
              ))}
            </Tabs>
            {/* The status dots are not shown on the projects view */}
            {(isLogTab || view !== 'projects') && (
              <div className="pb-2">
                <PCRStatusLegend />
              </div>
            )}
          </div>
          {isLogTab ? (
            <PCRSubmissionLog logApi={logApi} />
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
