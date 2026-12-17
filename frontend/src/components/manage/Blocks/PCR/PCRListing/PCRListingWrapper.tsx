import { useContext, useEffect, useRef, useState } from 'react'

import HeaderTitle from '@ors/components/theme/Header/HeaderTitle'
import CustomLink from '@ors/components/ui/Link/Link'
import { PageHeading } from '@ors/components/ui/Heading/Heading'
import {
  RedirectBackButton,
  CreateButton,
  SubmitButton,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import { PCRStatusLegend, PCRViewToggle } from './ListingHelperComponents'
import PCRBulkExtractionModal from './PCRBulkExtractionModal'
import PCRFiltersSelectedOpts from './PCRFiltersSelectedOpts'
import PCRSubmissionLog from './PCRSubmissionLog'
import PCRFilters from './PCRFilters'
import PCRTable from './PCRTable'
import {
  PCR_LISTING_STORAGE_KEY,
  LOG_TAB,
  pcrTabs,
  listingViews,
  logViews,
  initialFilters,
} from '../constants'
import {
  PCRViewType,
  PCRListingViewType,
  PCRLogViewType,
  SelectedRowType,
} from '../interfaces'
import {
  getInitialState,
  getStatusParam,
  getParams,
  getStatusKey,
  isStatusAllowedInView,
  keepAllowedStatuses,
} from './listingUtils'
import { useGetPCRSubmissionLog } from '../hooks/useGetPCRSubmissionLog'
import { useGetPCRProjects } from '../hooks/useGetPCRProjects'
import { useGetPcrFilters } from '../hooks/useGetPcrFilters'
import { formatApiUrl, removeEmptyValues } from '@ors/helpers'
import { updateLocalStorage } from '@ors/storage'

import { filter, keys, map, omit } from 'lodash'
import { Tabs, Tab } from '@mui/material'

const PCRListingWrapper = () => {
  const form = useRef<HTMLFormElement>(null)

  const { canEditPCR } = useContext(PermissionsContext)

  const [initialState] = useState(getInitialState)
  const [activeTab, setActiveTab] = useState(initialState.activeTab)
  const [listingView, setListingView] = useState(initialState.listingView)
  const [logView, setLogView] = useState(initialState.logView)
  const [pcrStatuses, setPcrStatuses] = useState(initialState.pcrStatuses)
  const [filters, setFilters] = useState(initialState.filters)
  const [selectedRow, setSelectedRow] = useState<SelectedRowType | null>(null)
  const [isExtractionModalOpen, setIsExtractionModalOpen] = useState(false)

  useEffect(() => {
    updateLocalStorage(PCR_LISTING_STORAGE_KEY, {
      activeTab,
      listingView,
      logView,
      pcrStatuses,
      filters: omit(filters, keys(initialFilters)),
    })
  }, [activeTab, listingView, logView, pcrStatuses, filters])

  const pcrProjects = useGetPCRProjects(
    initialState.listingParams,
    !initialState.isLogTab,
  )

  const pcrSubmissionLog = useGetPCRSubmissionLog(
    initialState.logParams,
    initialState.isLogTab,
  )

  const { data: filterOptions, setParams: setParamsFilters } = useGetPcrFilters(
    initialState.isLogTab ? initialState.logParams : initialState.listingParams,
  )

  const isLogTab = activeTab === LOG_TAB
  const activeView = isLogTab ? logView : listingView

  const optionsByField = {
    status: filterOptions?.status ?? [],
    pcr_status: filter(filterOptions?.pcr_status, ({ id }) =>
      isStatusAllowedInView(activeView, id),
    ),
    country: filterOptions?.country ?? [],
    lead_agency: filterOptions?.lead_agency ?? [],
    cluster: filterOptions?.cluster ?? [],
    project_type: filterOptions?.project_type ?? [],
    sector: filterOptions?.sector ?? [],
    category: filterOptions?.category ?? [],
    pcr_due: filterOptions?.pcr_due ?? [],
    ad_hoc_pcr: filterOptions?.ad_hoc_pcr ?? [],
    pcr_submission_year: filterOptions?.pcr_submission_year ?? [],
  }

  const handleFilterChange = (updatedFilters: Record<string, any>) => {
    setFilters((filters) => ({ ...filters, ...updatedFilters }))
  }

  const applyParams = (params: Record<string, any>, isLog = isLogTab) => {
    if (isLog) {
      pcrSubmissionLog.setParams(params)
    } else {
      pcrProjects.setParams(params)
    }

    setParamsFilters(params)
  }

  const handleParamsChange = (params: Record<string, any>) =>
    applyParams(
      'pcr_status' in params
        ? {
            ...params,
            pcr_status: getStatusParam(activeView, params.pcr_status),
          }
        : params,
    )

  const filtersProps = {
    form,
    filters,
    optionsByField,
    handleFilterChange,
    handleParamsChange,
  }

  const updateViewFilters = (view: PCRViewType, isLog: boolean) => {
    const updatedPcrStatuses = {
      ...pcrStatuses,
      [getStatusKey(activeView, isLogTab)]: filters.pcr_status ?? [],
    }

    const viewFilters = keepAllowedStatuses(
      {
        ...filters,
        pcr_status: updatedPcrStatuses[getStatusKey(view, isLog)] ?? [],
      },
      view,
    )

    setPcrStatuses(updatedPcrStatuses)
    handleFilterChange({ pcr_status: viewFilters.pcr_status })

    return viewFilters
  }

  const handleChangeTab = (tab: number) => {
    const isLog = tab === LOG_TAB
    const view = isLog ? logView : listingView

    setActiveTab(tab)

    const viewFilters = updateViewFilters(view, isLog)
    const params = getParams(viewFilters, view, isLog)

    if (isLog) {
      pcrSubmissionLog.setApiSettings((prev) => ({
        ...prev,
        options: {
          ...prev.options,
          triggerIf: true,
          params: {
            ...params,
            ordering: prev.options?.params?.ordering ?? params.ordering,
          },
        },
      }))

      setParamsFilters(params)
    } else {
      pcrProjects.setApiSettings((prev) => ({
        ...prev,
        options: { ...prev.options, triggerIf: true },
      }))

      applyParams(params, false)
    }
  }

  const handleChangeListingView = (value: PCRListingViewType) => {
    setListingView(value)
    setSelectedRow(null)

    const viewFilters = updateViewFilters(value, false)
    applyParams(getParams(viewFilters, value), false)
  }

  const handleChangeLogView = (value: PCRLogViewType) => {
    setLogView(value)

    const viewFilters = updateViewFilters(value, true)
    applyParams(
      {
        pcr_status: getStatusParam(value, map(viewFilters.pcr_status, 'id')),
        offset: 0,
      },
      true,
    )
  }

  const listingButtons =
    listingView === 'projects' ? (
      <CreateButton
        title="Raise a PCR"
        href={`/pcr/${selectedRow?.projectId}/create`}
        isDisabled={
          !canEditPCR || !selectedRow?.projectId || !!selectedRow.pcrId
        }
        className="!mb-0"
      />
    ) : (
      <div className="flex flex-wrap items-center gap-3">
        <SubmitButton
          title="Bulk extraction"
          onSubmit={() => setIsExtractionModalOpen(true)}
          isDisabled={pcrProjects.loading || !pcrProjects.count}
          className="h-10 text-lg disabled:border-0"
        />
        <CreateButton
          title="Edit PCR"
          href={`/pcr/${selectedRow?.projectId}/${selectedRow?.pcrId}/edit`}
          isDisabled={
            !selectedRow?.editable ||
            !selectedRow?.projectId ||
            !selectedRow?.pcrId
          }
          className="!mb-0"
        />
      </div>
    )

  const exportLogParams = removeEmptyValues(
    omit(pcrSubmissionLog.params, keys(initialFilters)),
  )
  const exportLogUrl = formatApiUrl(
    `api/pcr-metaprojects/export_submission_log/?${new URLSearchParams(exportLogParams)}`,
  )

  const exportSubmissionLogButton = (
    <CustomLink
      className="h-10 py-2 text-lg"
      href={exportLogUrl}
      disabled={pcrSubmissionLog.loading || !pcrSubmissionLog.count}
      variant="contained"
      color="secondary"
      button
    >
      Export
    </CustomLink>
  )

  return (
    <>
      <HeaderTitle>
        <div className="flex flex-wrap justify-between gap-3">
          <div>
            <RedirectBackButton />
            <PageHeading>Project Completion Reports</PageHeading>
          </div>
          <div className="ml-auto mt-auto flex">
            {isLogTab ? exportSubmissionLogButton : listingButtons}
          </div>
        </div>
      </HeaderTitle>
      <div
        key={`${listingView}-${logView}-${JSON.stringify(filters)}`}
        className="flex flex-col gap-6"
      >
        <div className="flex flex-col gap-2.5">
          <div className="flex flex-col justify-between gap-4 md:flex-row">
            <PCRFilters view={activeView} {...filtersProps} />
            {isLogTab ? (
              <PCRViewToggle
                ariaLabel="PCR submissions log view"
                value={logView}
                options={logViews}
                onChange={handleChangeLogView}
              />
            ) : (
              <PCRViewToggle
                ariaLabel="PCR listing view"
                value={listingView}
                options={listingViews}
                onChange={handleChangeListingView}
              />
            )}
          </div>
          <PCRFiltersSelectedOpts view={activeView} {...filtersProps} />
        </div>
        <div>
          <div className="flex flex-col-reverse gap-2 border-0 border-b border-solid border-primary md:flex-row md:items-end">
            <Tabs
              aria-label="PCR tabs"
              className="sectionsTabs md:flex-1"
              variant="scrollable"
              scrollButtons="auto"
              allowScrollButtonsMobile
              TabIndicatorProps={{ className: 'h-0' }}
              value={activeTab}
              onChange={(_, newValue) => handleChangeTab(newValue)}
            >
              {map(pcrTabs, (label) => (
                <Tab key={label} label={label} />
              ))}
            </Tabs>
            {(isLogTab || listingView !== 'projects') && <PCRStatusLegend />}
          </div>
          {isLogTab ? (
            <PCRSubmissionLog submissionLog={pcrSubmissionLog} />
          ) : (
            <PCRTable
              view={listingView}
              {...{
                pcrProjects,
                selectedRow,
                setSelectedRow,
              }}
            />
          )}
        </div>
      </div>
      {isExtractionModalOpen && (
        <PCRBulkExtractionModal
          params={pcrProjects.params}
          totalCount={pcrProjects.count ?? 0}
          onClose={() => setIsExtractionModalOpen(false)}
        />
      )}
    </>
  )
}

export default PCRListingWrapper
