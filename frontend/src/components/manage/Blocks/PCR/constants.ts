import { PCRViewType, PCRListingViewType, PCRLogViewType } from './interfaces'

export const initialFilters = { offset: 0, limit: 50 }

export const listingFiltersByValue = [
  'category',
  'pcr_status',
  'pcr_due',
  'ad_hoc_pcr',
  'pcr_submission_year',
]
export const managePcrsFiltersByValue = ['category', 'completed_only']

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

export const listingFiltersWithLabel = [
  'pcr_due',
  'ad_hoc_pcr',
  'pcr_submission_year',
]

export const PCR_LISTING_STORAGE_KEY = 'pcrListing'
export const LISTING_TAB = 0
export const LOG_TAB = 1

export const pcrTabs = ['Submissions', 'Submissions Log']

export const initialParams = {
  search: '',
  country_id: [],
  lead_agency_id: [],
  cluster_id: [],
  project_type_id: [],
  sector_id: [],
  category: [],
  status_id: [],
  pcr_status: [],
  pcr_due: [],
  ad_hoc_pcr: [],
  pcr_submission_year: [],
  pcr_submission_date_after: '',
  pcr_submission_date_before: '',
}

export const pcrFieldsMapping: { [key: string]: string } = {
  region: 'Region',
  country: 'Country',
  lead_agency: 'Lead agency',
  cooperating_agency: 'Cooperating agency',
  cluster: 'Cluster',
  project_type: 'Type',
  sector: 'Sector',
  subsectors: 'Subsector',
  category: 'Category',
  pcr_due: 'PCR due',
  ad_hoc_pcr: 'Ad-hoc PCR',
  pcr_submission_date: 'PCR submission date',
  pcr_submission_year: 'Submission year',
  pcr_approval_date: 'PCR endorsement date',
  completed_only: 'Status',
  title: 'Title',
  metacode: 'Metacode',
  status: 'Status',
  pcr_status: 'PCR status',
  code: 'Code',
  tranche: 'Tranche',
  agency: 'Agency',
  total_fund: 'Project funding',
  support_cost_psc: 'Project support costs',
  decisions: 'Relevant decision(s)',
  project_date_approved: 'Date of approval of the project',
  project_date_completion: 'Date of completion of the project',
  phase_out_ods_actual: 'ODP phase-out (Actual)',
  phase_out_ods_approved: 'ODP phase-out (Approved)',
  phase_out_co2_eq_t_actual: 'HFCs phased-down (CO2 eq-tonnes) (Actual)',
  phase_out_co2_eq_t_approved: 'HFCs phased-down (CO2 eq-tonnes) (Approved)',
  total_number_of_enterprises: 'Number of enterprises',
  mlf_funding_approved: 'MLF funding approved',
  mlf_funding_disbursed: 'MLF funding disbursed',
  mlf_funding_returned: 'MLF funding returned',
  total_mlf_funding_approved: 'Total MLF funding approved',
  total_mlf_funding_disbursed: 'Total MLF funding disbursed',
  total_mlf_funding_returned: 'Total MLF funding returned',
  financial_figures_status: 'Financial figures status',
  financial_figures_status_explanation:
    'Financial figures - explanations, if needed',
  addresses: 'Address(es) of enterprise(s) and project site(s), if applicable',
  project_goal_achieved: 'All project goals achieved',
  project_goal_achieved_explanation:
    'If no, please provide a brief explanation',
  rating: 'Overall rating',
  rating_explanation_other: 'Specify rating',
  rating_explanation: 'Please explain your rating',
  entity: 'Entity user inputting the comment on behalf',
  comment: 'Comment',
  completed_by: 'Completion report done by',
  completed_by_date: 'Date',
  funds_disbursed: 'Funds disbursed',
  actual_date_of_completion: 'Actual date of completion',
  substance_from: 'Substance converted from',
  substance_to: 'Substance converted to',
  address: 'Address of enterprise',
  disposal_type: 'Disposal type',
  disposal_date: 'Date of disposal',
  activity_title: 'Activity title',
  planned_output: 'Planned output(s)',
  actual_activity_output: 'Actual output(s)',
  additional_remarks: 'Additional remarks, if applicable',
  alternative_technologies_not_applicable:
    'Is the alternative technology applicable to this project?',
  enterprises_not_applicable: 'Are enterprises applicable to this project?',
  equipments_not_applicable: 'Is equipment applicable to this project?',
  delay_clusters: 'Delay cluster',
  root_causes_of_delay: 'Root cause of delay',
  root_cause_id: 'Root cause',
  delay_cluster_id: 'Delay cluster',
  delay_id: 'Cause of delay',
  description: 'Description',
  description_roots_causes_of_delay: 'Description',
  action_taken: 'Action taken',
  lesson_id: 'Lesson learned',
  lessons: 'Lesson learned',
  recommendations: 'Recommendation',
  goals: 'SDG',
  evidences: 'Supporting evidence',
  project_preparation: 'Project cycle phase',
  qualitative_description: 'Qualitative description',
  prefilled: 'Gender policy implemented',
  sdg_applying:
    'Did the project contribute to any Sustainable Development Goals (SDGs)?',
  sdg_not_applying_explanation: 'Explanation',
  goal_id: 'SDG',
  section_id: 'Section',
  filename: 'File name',
  file: 'File',
}

export const viewPcrFieldsMapping: { [key: string]: string } = {
  total_mlf_funding_approved: 'MLF funding approved',
  total_mlf_funding_disbursed: 'MLF funding disbursed',
  total_mlf_funding_returned: 'MLF funding returned',
}

export const pcrFieldsErrorsMapping: { [key: string]: string } = {
  project_submission_status: 'Submission status',
  financial_figures_status_explanation: 'Financial figures - explanations',
  addresses: 'Address(es) of enterprise(s) and project site(s)',
  project_goal_achieved_explanation: 'All project goals achieved explanation',
  rating_explanation: 'Rating explanation',
  additional_comments: 'Additional comment',
  comment: 'Comment',
  alternative_technologies: 'Alternative technology',
  enterprises: 'Enterprise',
  equipments: 'Equipment',
  overall_assessment_highlights: 'Activity',
  project_components: 'Project component',
  delay_causes: 'Cause of delay',
  learned_lessons: 'Lesson learned',
  gender_mainstreamings: 'Gender mainstreaming',
  sustainable_development_goals: 'SDG',
  sdg_applying:
    'Project contributing to any Sustainable Development Goals (SDGs)',
  supporting_evidences: 'Supporting evidence',
}

export const categoryOpts = [
  { id: 'Individual', name: 'IND' },
  { id: 'Multi-year agreement', name: 'MYA' },
]

export const booleanFieldOpts = [
  { id: 'Yes', name: 'Yes' },
  { id: 'No', name: 'No' },
]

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

export const pcrStatusColors: Record<string, string> = {
  Draft: '#EE8E34',
  Revision: '#EE3939',
  Submitted: '#4191CD',
  Endorsed: '#36A41D',
}

export const completedOnlyOpts = [
  { id: 'Yes', name: 'Completed' },
  { id: 'No', name: 'Not completed' },
]

export const extendedBooleanFieldOpts = [
  ...booleanFieldOpts,
  { id: 'Not applicable', name: 'N/A' },
]

export const financialFiguresTypeOptions = [
  { id: 'Provisional', name: 'Provisional' },
  { id: 'Final', name: 'Final' },
]

export const disposalTypeOptions = [
  { id: 1, name: 'Disposal type 1', label: 'Disposal type 1' },
  { id: 2, name: 'Disposal type 2', label: 'Disposal type 2' },
  { id: 3, name: 'Disposal type 3', label: 'Disposal type 3' },
]

export const projectPhaseOptions = [
  { id: 'Project preparation', name: 'Project preparation' },
  { id: 'Planning/Formulation', name: 'Planning/Formulation' },
  { id: 'Implementation', name: 'Implementation' },
  { id: 'Monitoring and Reporting', name: 'Monitoring and Reporting' },
]

export const initialOverviewData = {
  financial_figures_status: '',
  financial_figures_status_explanation: '',
  addresses: '',
  project_goal_achieved: '',
  project_goal_achieved_explanation: '',
  rating: '',
  rating_explanation_other: '',
  rating_explanation: '',
  additional_comments: [],
  completed_by: '',
  completed_by_date: '',
}

export const initialActivitiesData = {
  activity_title: '',
  planned_output: '',
  actual_activity_output: '',
  additional_remarks: '',
}

export const defaultSummaryOfKeyDataErrors = {
  general: {},
  alternative_technologies: {},
  enterprises: {},
  equipments: {},
}

export const requiredMessage = 'This field is required.'
export const submitRequiredMessage = 'This field is required for submission.'
export const notApprovedProjectMessage = 'Project is not approved yet.'
export const sameSubstanceMessage =
  'The substance converted to must be different from the substance converted from.'

export const summaryOfKeyDataField = 'pcr_projects'
export const delayField = 'delay_causes'
export const cdField = 'delay_clusters'
export const dcField = 'root_causes_of_delay'
export const llField = 'lessons'
export const prField = 'recommendations'
export const ppField = 'gender_mainstreamings'
export const sdgsContributionField = 'sustainable_development_goals'
export const sdgsField = 'goals'
export const sdgAgencyErrorsField = 'sdg_agency_errors'
export const agencyErrorsField = 'agency_errors'
export const supportingEvidencesField = 'supporting_evidences'
export const evidencesField = 'evidences'

export const overviewRequiredFields = [
  'financial_figures_status',
  'financial_figures_status_explanation',
  'addresses',
  'project_goal_achieved',
  'project_goal_achieved_explanation',
  'rating',
  'rating_explanation_other',
  'rating_explanation',
  'completed_by',
  'completed_by_date',
] as const

export const summaryOfKeyDataRowFields = {
  alternative_technologies: ['substance_from', 'substance_to'],
  enterprises: ['name', 'address'],
  equipments: ['name', 'description', 'disposal_type', 'disposal_date'],
} as const

export const summaryOfKeyDataNotApplicableFields = {
  alternative_technologies: 'alternative_technologies_not_applicable',
  enterprises: 'enterprises_not_applicable',
  equipments: 'equipments_not_applicable',
} as const

export const borderedValueClassname =
  'rounded border border-solid border-primary px-2 py-1 leading-tight w-fit !font-medium'
export const borderedValueContainerClassname = {
  containerClassname: '!flex-row gap-4 items-center',
  valueClassname: borderedValueClassname,
}

const valueClassname = 'min-w-0 flex-1 !text-black !font-normal !text-lg'
const labelClassname = 'self-start mt-0.5'

const commonClassnames = { labelClassname, valueClassname }

export const overviewTextareaClassname = {
  containerClassname: '!gap-2 lg:!gap-20 lg:!flex-row w-full lg:w-[85%]',
  labelClassname: labelClassname + ' lg:w-[20%]',
  valueClassname: valueClassname,
}

export const pcTitleClassname = {
  containerClassname: 'gap-2',
  labelClassname: 'uppercase text-mlfs-hlYellow text-lg',
  valueClassname: 'text-white !font-medium !text-3xl',
}

export const textareaClassname = {
  containerClassname: 'w-full lg:w-[65%] p-0',
  ...commonClassnames,
}

export const substanceValueClassname = {
  containerClassname: 'min-w-0',
  labelClassname: 'sm:hidden',
  valueClassname: 'break-words',
}

export const fundingFields = [
  'mlf_funding_approved',
  'mlf_funding_disbursed',
  'mlf_funding_returned',
]

export const borderedContainerClassname = 'border border-solid border-[#e5e7eb]'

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

export const pcrSectionPayloadKeys: Record<string, string[]> = {
  summary_of_key_data: [summaryOfKeyDataField],
  results_assessment: ['overall_assessment_highlights'],
  delay_causes: [delayField],
  learned_lessons: ['learned_lessons', 'future_project_recommendations'],
  gender_mainstreaming: [ppField],
  sdgs_contribution: [sdgsContributionField],
  supporting_evidences: [supportingEvidencesField],
}

export const pcrSectionDataKeys: Record<string, string[]> = {
  overview: ['overview', 'impact_indicators'],
  learned_lessons: ['learned_lessons', 'future_project_recommendations'],
}
