import {
  PCRListingViewType,
  PCRLogViewType,
  PCRViewType,
} from './listingInterfaces'

export const PCR_LISTING_STORAGE_KEY = 'pcrListing'
export const LISTING_TAB = 0
export const LOG_TAB = 1

export const listingViews: { id: PCRListingViewType; label: string }[] = [
  { id: 'projects', label: 'Projects' },
  { id: 'drafts', label: 'Drafts' },
  { id: 'completed', label: 'Completed' },
]

export const logViews: { id: PCRLogViewType; label: string }[] = [
  { id: 'all', label: 'View all' },
  { id: 'drafts', label: 'Drafts' },
  { id: 'completed', label: 'Completed' },
]

export const pcrStatusesByView: Record<PCRViewType, string[]> = {
  projects: [],
  drafts: ['Draft', 'Revision'],
  completed: ['Submitted', 'Endorsed'],
  all: ['Draft', 'Revision', 'Submitted', 'Endorsed'],
}

export const listingFiltersWithLabel = [
  'pcr_due',
  'ad_hoc_pcr',
  'pcr_submission_year',
]

export const listingFiltersByValue = [
  'category',
  'pcr_status',
  'pcr_due',
  'ad_hoc_pcr',
  'pcr_submission_year',
]

export const listingSelectedOptsFields = [
  'status',
  'pcr_status',
  'country',
  'lead_agency',
  'cluster',
  'project_type',
  'sector',
  'category',
  'pcr_due',
  'ad_hoc_pcr',
  'pcr_submission_year',
]

export const pcrStatusColors: Record<string, string> = {
  Draft: '#EE8E34',
  Revision: '#EE3939',
  Submitted: '#4191CD',
  Endorsed: '#36A41D',
}

export const pcrExportSections = [
  { id: 'overview', label: 'Overview' },
  { id: 'summary_of_key_data', label: 'Summary of key data' },
  { id: 'project_results', label: 'Project results' },
  { id: 'causes_of_delay', label: 'Causes of delay' },
  { id: 'lessons_learned', label: 'Lessons learned' },
  { id: 'gender_mainstreaming', label: 'Gender mainstreaming' },
  { id: 'sdgs', label: 'SDGs contribution' },
  { id: 'supporting_evidence', label: 'Supporting documents (file names)' },
]

export const pcrExportFormats = [
  {
    id: 'pdf',
    label: 'PDF',
    description:
      'A ZIP file with one PDF document per PCR. Legacy PCRs are included as their original PDF files.',
  },
  {
    id: 'docx',
    label: 'Word',
    description:
      'A ZIP file with one Word document per PCR. Legacy PCRs are included as their original PDF files.',
  },
  {
    id: 'xlsx',
    label: 'Excel',
    description:
      'One Excel file with the selected sections of all the PCRs, one sheet per section. Legacy PCRs are only available as their original PDF files, so they are not included.',
  },
]
