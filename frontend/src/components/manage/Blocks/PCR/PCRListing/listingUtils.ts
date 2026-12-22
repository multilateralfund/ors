import { PCRViewType } from './listingInterfaces'
import { initialFilters } from '../constants'
import {
  PCR_LISTING_STORAGE_KEY,
  LISTING_TAB,
  LOG_TAB,
  listingViews,
  logViews,
  pcrStatusesByView,
} from './listingConstants'
import { loadLocalStorage } from '@ors/storage'

import { filter, find, includes, map, mapValues } from 'lodash'

export const getStatusKey = (view: PCRViewType, isLog = false) =>
  isLog ? `log_${view}` : view

export const isStatusAllowedInView = (view: PCRViewType, status: string) =>
  includes(pcrStatusesByView[view], status)

export const keepAllowedStatuses = (
  filters: Record<string, any>,
  view: PCRViewType,
): Record<string, any> => ({
  ...filters,
  pcr_status: filter(filters.pcr_status, ({ id }) =>
    isStatusAllowedInView(view, id),
  ),
})

const getPcrListingOrdering = (view: PCRViewType, isLog: boolean) =>
  isLog ? '-created_at' : view === 'projects' ? '-pcr_due' : 'umbrella_code'

export const getFilterKey = (field: string, filtersByValue: string[]) =>
  filtersByValue.includes(field) ? field : field + '_id'

export const getPcrHiddenFilters = (view: PCRViewType) =>
  view === 'projects'
    ? [
        'pcr_status',
        'pcr_submission_date_after',
        'pcr_submission_date_before',
        'pcr_submission_year',
      ]
    : ['pcr_due', 'ad_hoc_pcr']

export const getStatusParam = (
  view: PCRViewType,
  value: string | string[] | undefined,
) => {
  if (view === 'projects') {
    return ''
  }

  const selectedStatuses = Array.isArray(value)
    ? value
    : (value ?? '').split(',')

  const statuses = filter(selectedStatuses, (status) =>
    isStatusAllowedInView(view, status),
  )

  return (statuses.length > 0 ? statuses : pcrStatusesByView[view]).join(',')
}

export const getParams = (
  filters: Record<string, any>,
  view: PCRViewType,
  isLog = false,
) => {
  const hiddenFilters = getPcrHiddenFilters(view)

  return {
    ...mapValues(filters, (value, field) =>
      !hiddenFilters.includes(field)
        ? Array.isArray(value)
          ? map(value, 'id').join(',')
          : value
        : '',
    ),
    pcr_submitted: !isLog ? (view === 'projects' ? 'No' : 'Yes') : '',
    pcr_status: getStatusParam(view, map(filters.pcr_status, 'id')),
    ...initialFilters,
    ordering: getPcrListingOrdering(view, isLog),
  }
}

export const getInitialState = () => {
  const storedState = loadLocalStorage(PCR_LISTING_STORAGE_KEY) ?? {}

  const listingView =
    find(listingViews, { id: storedState.listingView })?.id ?? 'projects'
  const logView = find(logViews, { id: storedState.logView })?.id ?? 'all'

  const storedStatuses: Record<string, any[]> = storedState.pcrStatuses ?? {}
  const storedFilters = { ...storedState.filters, ...initialFilters }

  const isLogTab = storedState.activeTab === LOG_TAB

  const listingFilters = keepAllowedStatuses(
    isLogTab
      ? {
          ...storedFilters,
          pcr_status: storedStatuses[getStatusKey(listingView)] ?? [],
        }
      : storedFilters,
    listingView,
  )
  const logFilters = keepAllowedStatuses(
    isLogTab
      ? storedFilters
      : {
          ...storedFilters,
          pcr_status: storedStatuses[getStatusKey(logView, true)] ?? [],
        },
    logView,
  )

  return {
    activeTab: isLogTab ? LOG_TAB : LISTING_TAB,
    isLogTab,
    listingView,
    logView,
    pcrStatuses: storedStatuses,
    filters: isLogTab ? logFilters : listingFilters,
    listingParams: getParams(listingFilters, listingView),
    logParams: getParams(logFilters, logView, true),
  }
}
