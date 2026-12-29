import { initialFilters } from '../constants'

const defaultCategory = { id: 'Multi-year agreement', name: 'MYA' }
const defaultCompletedOnly = { id: 'Yes', name: 'Completed' }

export const defaultFilters = {
  ...initialFilters,
  category: [defaultCategory],
  completed_only: [defaultCompletedOnly],
}

export const initialParams = {
  search: '',
  region_id: [],
  country_id: [],
  lead_agency_id: [],
  cluster_id: [],
  category: [],
  completed_only: [],
}

export const projectsInitialParams = {
  ...initialFilters,
  pcr_submitted: ['No'],
  pcr_due: ['No'],
  category: [defaultCategory.id],
  completed_only: [defaultCompletedOnly.id],
}

export const pcrDueInitialParams = {
  ...projectsInitialParams,
  pcr_due: ['Yes'],
}

export const filtersByValue = ['category', 'completed_only']
export const selectedOptsFields = [
  'region',
  'country',
  'lead_agency',
  'cluster',
  'category',
  'completed_only',
]

export const actionText = {
  mark: 'mark as PCR due',
  unmark: 'remove PCR due status',
}
