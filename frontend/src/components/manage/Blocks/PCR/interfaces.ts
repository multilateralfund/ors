import { Dispatch, SetStateAction, RefObject } from 'react'

import { useGetPCRProjects } from './hooks/useGetPCRProjects'
import { PCRMetaProjectType } from '@ors/types/api_projects'

export type PCRUpdatedMetaproject = PCRMetaProjectType & {
  isMetaproject: boolean
  isExpanded: boolean
  metaprojectId: number
}

export type PCRListingViewType = 'projects' | 'drafts' | 'completed'
export type PCRLogViewType = 'all' | 'drafts' | 'completed'
export type PCRViewType = PCRListingViewType | PCRLogViewType

export type SelectedRowType = {
  projectId: number | null
  pcrId: number | null
  editable: boolean
}

export type PCRTableProps = {
  view: PCRListingViewType
  pcrProjects: ReturnType<typeof useGetPCRProjects>
  selectedRow: SelectedRowType | null
  setSelectedRow: (row: SelectedRowType | null) => void
}

export type PCRFiltersProps = {
  form: RefObject<HTMLFormElement>
  filters: Record<string, any>
  optionsByField: Record<string, any>
  handleFilterChange: (newFilters: { [key: string]: any }) => void
  handleParamsChange: (params: { [key: string]: any }) => void
}

export type PCRSelectFilterProps = Pick<
  PCRFiltersProps,
  'filters' | 'optionsByField' | 'handleFilterChange' | 'handleParamsChange'
> & { field: string; filtersByValue: string[] }

export type PCRViewToggleProps<T extends PCRViewType> = {
  ariaLabel: string
  value: T
  options: { id: T; label: string }[]
  onChange: (value: T) => void
}

export interface PCRImpactIndicatorType {
  field: string
  label: string
  data_type: 'number' | 'decimal' | 'boolean'
  value: number | boolean | string | null
  prefilled_value: number | boolean | null
  prefilled: boolean
  editable: boolean
}

export interface PCRDefaultData {
  country: number
  decisions: number[]
  meta_project_id: number
  project_date_approved: string | null
  project_date_completion: string | null
  phase_out_ods_actual: string | null
  phase_out_ods_approved: string | null
  phase_out_co2_eq_t_actual: string | null
  phase_out_co2_eq_t_approved: string | null
  total_number_of_enterprises: string | null
  impact_indicators: PCRImpactIndicatorType[]
  last_tranche_warning: PCRLastTrancheWarningType | null
}

type AdditionalCommentType = { entity: string; comment: string }

export interface PCROverviewProps {
  mlf_funding_approved: Record<number, number>
  mlf_funding_disbursed: Record<number, number>
  mlf_funding_returned: Record<number, number>
  total_mlf_funding_approved: number
  total_mlf_funding_disbursed: number
  total_mlf_funding_returned: number
  total_number_of_enterprises: number
  alternative_technologies: PCRAlternativeTechnologyType[]
}

export interface PCROverviewData {
  financial_figures_status: string
  financial_figures_status_explanation: string
  addresses: string
  project_goal_achieved: string
  project_goal_achieved_explanation: string
  rating: string
  rating_explanation_other: string
  rating_explanation: string
  additional_comments: AdditionalCommentType[]
  completed_by: string
  completed_by_date: string
}

export type Activity = {
  activity_title: string
  planned_output: string
  actual_activity_output: string
  additional_remarks: string
}

export interface PCRResultsAssessmentData {
  agency_id: number
  overall_assessment_highlights: Activity[]
}

export interface PCRAlternativeTechnologyType {
  substance_from: number | null
  substance_to: number | null
}

export interface PCREnterpriseType {
  name: string
  address: string
}

export interface PCREquipmentType {
  name: string
  description: string
  disposal_type: number | null
  disposal_date: string
}

export interface PCRSummaryOfKeyDataType {
  project_id: number
  funds_disbursed: string
  actual_date_of_completion: string
  alternative_technologies_not_applicable: boolean
  alternative_technologies: PCRAlternativeTechnologyType[]
  enterprises_not_applicable: boolean
  enterprises: PCREnterpriseType[]
  equipments_not_applicable: boolean
  equipments: PCREquipmentType[]
  hasSavedData?: boolean
}

export type PCRProjectResponse = {
  project_id: number
  funds_disbursed?: string | null
  actual_date_of_completion?: string | null
  alternative_technologies_not_applicable?: boolean
  alternative_technologies?: PCRAlternativeTechnologyType[]
  enterprises_not_applicable?: boolean
  enterprises?: PCREnterpriseType[]
  equipments_not_applicable?: boolean
  equipments?: PCREquipmentType[]
}

export type PCRResponse = {
  id: number
  meta_project_id: number
  status: string
  version: number
  latest_pcr_id: number | null
  editable: boolean
  submission_date: string | null
  approval_date: string | null
  total_number_of_enterprises: string
  impact_indicators: PCRImpactIndicatorType[]
  financial_figures_status: string
  financial_figures_status_explanation: string
  addresses: string
  project_goal_achieved: string
  project_goal_achieved_explanation: string
  rating: string
  rating_explanation_other: string
  rating_explanation: string
  additional_comments: { entity: string; comment: string }[]
  completed_by: string
  completed_by_date: string | null
  pcr_projects: PCRProjectResponse[]
  overall_assessment_highlights: (Activity & { agency_id: number })[]
  delay_causes: {
    agency_id: number
    delay_cluster_id: number | null
    delay_cluster: { name: string } | null
    root_causes_of_delay: {
      root_cause_id: number | null
      root_cause?: string
      description_roots_causes_of_delay: string
      action_taken: string
    }[]
  }[]
  learned_lessons: {
    agency_id: number
    lessons: {
      lesson_id: number | null
      lesson: string
      description: string
    }[]
  }[]
  future_project_recommendations: (Recommendation & { agency_id: number })[]
  gender_mainstreamings: (ProjectPhase & { agency_id: number })[]
  sustainable_development_goals: {
    agency_id: number
    sdg_applying: boolean
    sdg_not_applying_explanation: string
    goals: { goal_id: number; goal: string; description: string }[]
  }[]
  supporting_evidences: {
    agency_id: number
    section: string | null
    filename: string
    file: string
    download_url: string | null
  }[]
  history: PCRHistoryItem[]
}

export type PCRVersion = {
  id: number
  version: number
  status: string
  latest_pcr_id: number | null
}

export type PCRHistoryItem = {
  created_at: string
  user: {
    id: number
    username: string
    email: string
    first_name: string
    last_name: string
  }
  description: string
  lock_action: string | null
}

export type PCRSubmissionLogItem = PCRHistoryItem & {
  id: number
  pcr_id: number
  meta_project_id: number
  umbrella_code: string | null
  meta_project_type: string
  country: string | null
  lead_agency: string | null
  status: string
  version: number
}

type DelayCluster = {
  root_cause_id: number | null
  description_roots_causes_of_delay: string
  action_taken: string
}

export type CauseOfDelay = {
  delay_cluster_id: number | null
  root_causes_of_delay: DelayCluster[]
  uid?: string
}

export interface PCRCausesOfDelayData {
  agency_id: number
  delay_clusters: CauseOfDelay[]
}

type LessonLearned = { lesson_id: number | null; description: string }

export interface PCRLessonsLearnedData {
  agency_id: number
  lessons: LessonLearned[]
}

export type Recommendation = { title: string; description: string }

export interface PCRProjectRecommendationsData {
  agency_id: number
  recommendations: Recommendation[]
}

export type ProjectPhase = {
  project_preparation: string
  prefilled: string
  qualitative_description: string
}

export interface PCRGenderMainstreamingData {
  agency_id: number
  gender_mainstreamings: ProjectPhase[]
}

type Sdgs = { goal_id: number | null; description: string }

export interface PCRSdgsData {
  agency_id: number
  sdg_applying: boolean
  sdg_not_applying_explanation: string
  goals: Sdgs[]
}

type Evidence = {
  section_id: number | null
  filename: string
  file: File
  link?: string
}

export interface PCRSupportingEvidencesData {
  agency_id: number
  evidences: Evidence[]
}

export type FormattedSupportingEvidencesData = Evidence & { agency_id: number }

export interface PCRData {
  overview: PCROverviewData
  impact_indicators: PCRImpactIndicatorType[]
  summary_of_key_data: PCRSummaryOfKeyDataType[]
  results_assessment: PCRResultsAssessmentData[]
  delay_causes: PCRCausesOfDelayData[]
  learned_lessons: PCRLessonsLearnedData[]
  future_project_recommendations: PCRProjectRecommendationsData[]
  gender_mainstreaming: PCRGenderMainstreamingData[]
  sdgs_contribution: PCRSdgsData[]
  supporting_evidences: PCRSupportingEvidencesData[]
}

export type SetPCRData = (
  updater: SetStateAction<PCRData>,
  fieldName?: string,
) => void

export type PCRFormData = { PCRData: PCRData; setPCRData: SetPCRData }

export type ErrorType =
  | { [key: string]: string[] }
  | { [key: string]: string[] }[]
  | { [key: string]: string[] }[][]

export type WidgetPprops = {
  PCRData: PCRData
  setPCRData: Dispatch<SetStateAction<PCRData>>
  sectionIdentifier: keyof PCRData
  field: string
  errors: ErrorType
  indexes?: number[]
  subFields?: string[]
  disabled?: boolean
  className?: string
  excludeLabel?: boolean
}

export type FieldType = 'drop_down' | 'text' | 'boolean'

export type FieldHandler = (
  value: any,
  section: keyof PCRData,
  field: string,
  setState: SetPCRData,
  indexes?: number[],
  subFields?: string[],
) => void

export type PCRActionButtons = { setIsLoading: (isLoading: boolean) => void }

export type PCRLastTrancheType = {
  id: number
  code: string | null
  title: string
  tranche: number | null
  missing_indicators: { field: string; label: string }[]
}

export type PCRLastTrancheWarningType = {
  warning: string
  last_tranche_projects: PCRLastTrancheType[]
}

export type PCRRecoveryData = {
  data: PCRData
  removedEntries: Record<string, any>
}

export type EditPCROptions = {
  pcrData?: PCRData
  onErrors?: (errors: Record<string, any>) => void
}

export type OptionsType = { id: number | string; name: string }

export type ManagePCRsTableProps = {
  type: string
  pcrProjects: ReturnType<typeof useGetPCRProjects>
  projectIds?: number[]
  setProjectIds?: (ids: number[]) => void
  unmarkProjects?: (ids: number[]) => void
  updatePcrDueDate?: (id: number, date: string) => void
  filters: Record<string, any>
}

export type ArchivePCRActivity = {
  id: number
  sector: string | null
  sector_type: string | null
  type_of_activity: string | null
  planned_output: string | null
  actual_activity_output: string | null
  evaluation: number | null
  explanation: string | null
}

export type ArchivePCRDelayExplanation = {
  id: number
  agency: string | null
  category: string | null
  delay_cause: string | null
  measures_to_overcome: string | null
}

export type ArchivePCRLearnedLesson = {
  id: number
  agency: string | null
  category: string | null
  description: string | null
}

export type ArchivePCRSupportingEvidence = {
  id: number
  filename: string | null
  download_url: string
}

export type ArchivePCRResponse = {
  id: number
  meta_project_id: number
  umbrella_code: string | null
  status: string
  submission_date: string | null
  activities: ArchivePCRActivity[]
  delay_explanations: ArchivePCRDelayExplanation[]
  learned_lessons: ArchivePCRLearnedLesson[]
  supporting_evidences: ArchivePCRSupportingEvidence[]
}

export type ArchiveIndividualPCRLearnedLesson = {
  id: number
  description: string | null
  report_filename: string | null
}

export type ArchiveIndividualPCRSupportingEvidence =
  ArchivePCRSupportingEvidence & {
    document_type: 'report' | 'additional_document'
  }

export type ArchiveIndividualPCRResponse = {
  id: number
  project_id: number
  meta_project_id: number | null
  code: string | null
  legacy_code: string | null
  title: string | null
  status: string
  submission_date: string | null
  learned_lessons: ArchiveIndividualPCRLearnedLesson[]
  supporting_evidences: ArchiveIndividualPCRSupportingEvidence[]
}

export type PCRExportType = {
  id: number
  status: 'pending' | 'in_progress' | 'completed' | 'failed'
  output_format: string
  pcr_count: number
  filename: string
  error: string
  download_url: string | null
}
