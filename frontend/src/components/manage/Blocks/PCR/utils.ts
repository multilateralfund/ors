import { ClipboardEvent } from 'react'

import { formatNumberValue } from '@ors/components/manage/Blocks/Replenishment/utils'
import {
  getProjectDuration,
  getFormattedNumericValue,
  formatFieldLabel,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import {
  cdField,
  pcrFieldsMapping,
  pcrFieldsErrorsMapping,
  summaryOfKeyDataField,
  summaryOfKeyDataRowFields,
  summaryOfKeyDataNotApplicableFields,
  sdgsContributionField,
  supportingEvidencesField,
  submitRequiredMessage,
  notApprovedProjectMessage,
  sameSubstanceMessage,
  pcrSectionPayloadKeys,
  pcrSectionDataKeys,
} from './constants'
import {
  PCRData,
  PCRImpactIndicatorType,
  PCRFiltersViewType,
  PCRAlternativeTechnologyType,
  PCREnterpriseType,
  PCREquipmentType,
  PCRSummaryOfKeyDataType,
  PCRResultsAssessmentData,
  PCRCausesOfDelayData,
  PCRProjectRecommendationsData,
  PCRGenderMainstreamingData,
  PCRSdgsData,
  PCRSupportingEvidencesData,
  FormattedSupportingEvidencesData,
  PCRHistoryItem,
  OptionsType,
} from './interfaces'
import { useGetPCRDefaults } from './hooks/useGetPCRDefaults'
import { PCRMetaProjectType, ProjectType } from '@ors/types/api_projects'
import { ApiAgency } from '@ors/types/api_agencies'

import cx from 'classnames'
import dayjs from 'dayjs'
import {
  compact,
  filter,
  find,
  findIndex,
  flatMap,
  forEach,
  isEmpty,
  isNil,
  isObject,
  isPlainObject,
  lowerCase,
  map,
  max,
  omit,
  pick,
  reduce,
  some,
  sumBy,
  isString,
  keys,
  mapValues,
  omitBy,
  mergeWith,
  uniq,
  values,
} from 'lodash'

export type PCRSummaryProjectPayload = {
  project_id: number
  funds_disbursed: string | null
  actual_date_of_completion: string | null
  alternative_technologies_not_applicable: boolean
  alternative_technologies: PCRAlternativeTechnologyType[]
  enterprises_not_applicable: boolean
  enterprises: PCREnterpriseType[]
  equipments_not_applicable: boolean
  equipments: (Omit<PCREquipmentType, 'disposal_date'> & {
    disposal_date: string | null
  })[]
}

const hasText = (value: string) => value.trim() !== ''

const cleanNumber = (value: string) => {
  const cleanedValue = value.replace(/,/g, '').trim()
  return cleanedValue || undefined
}

const cleanDate = (value: string) => value.trim() || undefined

export const getMyaDateCompletion = (
  summaryOfKeyData: PCRSummaryOfKeyDataType[],
  currentValue: string | null,
) =>
  max(
    compact(
      map(summaryOfKeyData, ({ actual_date_of_completion }) =>
        cleanDate(actual_date_of_completion),
      ),
    ),
  ) ?? currentValue

export const isAlternativeTechnologySent = (
  entry: PCRAlternativeTechnologyType,
) => entry.substance_from !== null || entry.substance_to !== null

export const isEnterpriseSent = (entry: PCREnterpriseType) =>
  hasText(entry.name) || hasText(entry.address)

const isEquipmentSent = (entry: PCREquipmentType) =>
  hasText(entry.name) ||
  hasText(entry.description) ||
  entry.disposal_type !== null ||
  hasText(entry.disposal_date)

const cleanAlternativeTechnologies = (
  entries: PCRAlternativeTechnologyType[],
) => entries.filter(isAlternativeTechnologySent)

const cleanEnterprises = (entries: PCREnterpriseType[]) =>
  entries
    .map((entry) => ({
      name: entry.name.trim(),
      address: entry.address.trim(),
    }))
    .filter(isEnterpriseSent)

const cleanEquipments = (entries: PCREquipmentType[]) =>
  entries.filter(isEquipmentSent).map((entry) => ({
    name: entry.name.trim(),
    description: entry.description.trim(),
    disposal_type: entry.disposal_type,
    disposal_date: cleanDate(entry.disposal_date) ?? null,
  }))

export const buildPCRProjectPayload = (
  entry: PCRSummaryOfKeyDataType,
): PCRSummaryProjectPayload => ({
  project_id: entry.project_id,
  funds_disbursed: cleanNumber(entry.funds_disbursed) ?? null,
  actual_date_of_completion: cleanDate(entry.actual_date_of_completion) ?? null,
  alternative_technologies_not_applicable:
    entry.alternative_technologies_not_applicable,
  alternative_technologies: entry.alternative_technologies_not_applicable
    ? []
    : cleanAlternativeTechnologies(entry.alternative_technologies),
  enterprises_not_applicable: entry.enterprises_not_applicable,
  enterprises: entry.enterprises_not_applicable
    ? []
    : cleanEnterprises(entry.enterprises),
  equipments_not_applicable: entry.equipments_not_applicable,
  equipments: entry.equipments_not_applicable
    ? []
    : cleanEquipments(entry.equipments),
})

export const hasPCRProjectData = (entry: PCRSummaryOfKeyDataType) => {
  const payload = buildPCRProjectPayload(entry)

  return (
    payload.funds_disbursed !== null ||
    payload.actual_date_of_completion !== null ||
    payload.alternative_technologies_not_applicable ||
    payload.enterprises_not_applicable ||
    payload.equipments_not_applicable ||
    payload.alternative_technologies.length > 0 ||
    payload.enterprises.length > 0 ||
    payload.equipments.length > 0
  )
}

const isProjectSent = (entry: PCRSummaryOfKeyDataType) =>
  !!entry.hasSavedData || hasPCRProjectData(entry)

const alignRowErrors = (
  rows: any[],
  isSent: (row: any) => boolean,
  rowErrors: unknown,
) => {
  if (!Array.isArray(rowErrors) || !rowErrors.every(isObject)) {
    return rowErrors
  }

  let sentIndex = 0

  return map(rows, (row) => (isSent(row) ? (rowErrors[sentIndex++] ?? {}) : {}))
}

export const alignSummaryOfKeyDataErrors = (
  errors: Record<string, any>,
  summaryOfKeyData: PCRSummaryOfKeyDataType[],
) => {
  const projectsErrors = errors?.[summaryOfKeyDataField]

  if (!Array.isArray(projectsErrors)) {
    return errors
  }

  let sentIndex = 0

  const alignedErrors = map(summaryOfKeyData, (entry) => {
    if (!isProjectSent(entry)) {
      return {}
    }

    const projectErrors = projectsErrors[sentIndex++] ?? {}

    return {
      ...projectErrors,
      ...(projectErrors.alternative_technologies && {
        alternative_technologies: alignRowErrors(
          entry.alternative_technologies,
          isAlternativeTechnologySent,
          projectErrors.alternative_technologies,
        ),
      }),
      ...(projectErrors.enterprises && {
        enterprises: alignRowErrors(
          entry.enterprises,
          isEnterpriseSent,
          projectErrors.enterprises,
        ),
      }),
      ...(projectErrors.equipments && {
        equipments: alignRowErrors(
          entry.equipments,
          isEquipmentSent,
          projectErrors.equipments,
        ),
      }),
    }
  })

  return { ...errors, [summaryOfKeyDataField]: alignedErrors }
}

export const getValueToDisplay = (
  options: OptionsType[],
  value: number | null,
) => options.find((option) => option.id === value)?.name ?? ''

export const getOtherOptionId = (options: OptionsType[]) =>
  find(options, (option) => lowerCase(option.name).includes('other'))?.id

export const formatOptions = (options: [string, string][]) =>
  map(options, (option) => ({
    id: option[0],
    name: option[1],
  }))

export const formatAgencyData = <T extends { agency_id: number }>(
  data: T[],
  subField: keyof T,
) =>
  reduce(
    data,
    (acc: Record<string, any>[], entry) => {
      forEach(entry[subField] as object[], (subEntry) => {
        acc.push({ agency_id: entry.agency_id, ...subEntry })
      })

      return acc
    },
    [],
  )

export const checkHasErrors = (entry: Record<string, any>) =>
  entry && Object.keys(entry).length > 0

export const hasSectionErrors = (errors: Record<string, any>) =>
  Object.values(errors).some((error) => {
    if (!Array.isArray(error)) {
      return Object.values(error as Record<string, any>).some((nestedError) =>
        nestedError.some((item: Record<string, any>) =>
          Array.isArray(item.errors)
            ? item.errors.some(checkHasErrors)
            : checkHasErrors(item.errors),
        ),
      )
    }

    return error.some((item) => {
      if (Array.isArray(item)) {
        return item.some(checkHasErrors)
      }

      return typeof item === 'string' || checkHasErrors(item)
    })
  })

const formatNestedErrors = (
  errors: Record<string, any>,
  crtFieldNames: Record<string, string>,
  field: string,
  index: number,
) => {
  const errorFields = Object.keys(errors)

  if (errorFields.length !== 0) {
    const fieldNames = map(errorFields, (field) => crtFieldNames[field]).join(
      ', ',
    )
    const errorMessage =
      errorFields.length > 1 ? 'These fields are' : 'This field is'

    return {
      id: `${field}-${index}`,
      message: `${crtFieldNames[field]} ${index + 1} : ${fieldNames} - ${errorMessage} not valid.`,
    }
  }

  return null
}

export const formatErrors = (
  errors: { [key: string]: string[] },
  nestedField?: string,
  tabKey?: string,
) => {
  const extraFieldNames: Record<string, string> = !!tabKey
    ? {
        name:
          {
            enterprises: 'Name of enterprise',
            equipments: 'Name of equipment',
          }[tabKey] ?? '',
      }
    : {}

  const initialFieldNames = { ...pcrFieldsMapping, ...pcrFieldsErrorsMapping }
  const fieldNames = !!tabKey
    ? { ...initialFieldNames, ...extraFieldNames }
    : initialFieldNames

  return Object.entries(errors)
    .filter(([, error]) => error.length > 0)
    .flatMap(([field, error]) =>
      error
        .flatMap((nestedError, index) => {
          if (typeof nestedError === 'string') {
            return {
              id: `${field}-${index}`,
              message: `${fieldNames[field]}: ${nestedError}`,
            }
          } else {
            if (Array.isArray(nestedError)) {
              return reduce(
                nestedError,
                (acc: any[], entry: Record<string, any>, nestedIndex) => [
                  ...acc,
                  formatNestedErrors(entry, fieldNames, field, nestedIndex),
                  ...map(entry[nestedField!], (nestedEntry, deepNestedIndex) =>
                    formatNestedErrors(
                      nestedEntry,
                      fieldNames,
                      nestedField!,
                      deepNestedIndex,
                    ),
                  ),
                ],
                [],
              )
            }

            if (Object.keys(nestedError).length !== 0) {
              return formatNestedErrors(nestedError, fieldNames, field, index)
            }

            return null
          }
        })
        .filter(Boolean),
    )
}

export const formatImpactIndicatorsErrors = (
  errors: Record<string, any>,
  indicators: PCRImpactIndicatorType[],
) => {
  const labelsByMessage: Record<string, string[]> = {}

  forEach(indicators, ({ field, label }) => {
    forEach(errors[field], (message: string) => {
      labelsByMessage[message] = [
        ...(labelsByMessage[message] ?? []),
        formatFieldLabel(label),
      ]
    })
  })

  return map(labelsByMessage, (labels, message) => ({
    id: `impact-indicators-${message}`,
    message: `Impact indicators: ${labels.join(', ')}: ${
      labels.length > 1
        ? message.replace(/^This field is/, 'These fields are')
        : message
    }`,
  }))
}

export const getErrorIndex = (
  sectionData: any,
  field: string,
  crtAgencyId: number,
  index: number,
) => {
  const countByAgency = map(sectionData, (data) => ({
    [data.agency_id]: data[field].length,
  }))

  const crtAgencyIndex = findIndex(
    countByAgency,
    (entry) => Object.keys(entry)[0] === String(crtAgencyId),
  )

  return (
    sumBy(
      countByAgency.slice(0, crtAgencyIndex),
      (entry) => Object.values(entry)[0],
    ) + index
  )
}

const hasErrorMessage = (
  errors: Record<string, any>,
  messages: string[],
): boolean => {
  if (typeof errors === 'string') {
    return messages.includes(errors)
  }

  if (Array.isArray(errors)) {
    return errors.some((error) => hasErrorMessage(error, messages))
  }

  if (errors && typeof errors === 'object') {
    return Object.values(errors).some((error) =>
      hasErrorMessage(error, messages),
    )
  }

  return false
}

export const getSectionAgencies = (agencies: ApiAgency[], sectionData: any) =>
  agencies && agencies.length > 0
    ? map(
        sectionData,
        (entry) => find(agencies, (agency) => agency.id === entry.agency_id)!,
      )
    : []

const getCooperatingAgencies = (metaproject?: PCRMetaProjectType | null) =>
  uniq(
    compact(
      map(
        filter(
          metaproject?.projects,
          ({ agency_id }) => agency_id !== metaproject?.lead_agency_id,
        ),
        'agency',
      ),
    ),
  )

export const getCooperatingAgenciesComment = (
  metaproject?: PCRMetaProjectType | null,
) =>
  map(
    getCooperatingAgencies(metaproject),
    (agency) => `${agency}: \n\n\n`,
  ).join('')

const isSdgInPayload = (sdg: PCRSdgsData) =>
  sdg.goals.length > 0 || !sdg.sdg_applying

export const alignSdgsErrors = (
  errors: Record<string, any>,
  sdgs: PCRSdgsData[],
) => {
  const sdgsErrors = errors?.[sdgsContributionField]

  if (!Array.isArray(sdgsErrors)) {
    return errors
  }

  let sentIndex = 0

  return {
    ...errors,
    [sdgsContributionField]: map(sdgs, (sdg) =>
      isSdgInPayload(sdg) ? (sdgsErrors[sentIndex++] ?? {}) : {},
    ),
  }
}

export const normalizeErrors = (errors: Record<string, any>) =>
  Object.fromEntries(
    Object.entries(errors).filter(([, value]) => {
      if (!Array.isArray(value)) {
        return true
      }

      return some(value, checkHasErrors)
    }),
  )

export const setRequiredError = (
  errors: Record<string, any>,
  field: string,
  value: unknown,
) => {
  if (!String(value ?? '').trim()) {
    return { ...errors, [field]: [submitRequiredMessage] }
  }

  return errors[field]?.includes(submitRequiredMessage)
    ? omit(errors, [field])
    : errors
}

const setSameSubstanceError = (
  errors: Record<string, any>,
  row: Record<string, any>,
) => {
  const otherErrors = filter(
    errors.substance_to,
    (message) => message !== sameSubstanceMessage,
  )
  const substanceToErrors =
    !!row.substance_from && row.substance_from === row.substance_to
      ? [...otherErrors, sameSubstanceMessage]
      : otherErrors

  return isEmpty(substanceToErrors)
    ? omit(errors, ['substance_to'])
    : { ...errors, substance_to: substanceToErrors }
}

export const getSummaryOfKeyDataErrors = (
  project: PCRSummaryOfKeyDataType,
  prevErrors: Record<string, any> = {},
  isNotApproved = false,
) => {
  let updatedErrors = setRequiredError(
    setRequiredError(prevErrors, 'funds_disbursed', project.funds_disbursed),
    'actual_date_of_completion',
    project.actual_date_of_completion,
  )

  updatedErrors = isNotApproved
    ? {
        ...updatedErrors,
        project_submission_status: [notApprovedProjectMessage],
      }
    : omit(updatedErrors, ['project_submission_status'])

  forEach(summaryOfKeyDataRowFields, (rowFields, section) => {
    const crtSection = section as keyof typeof summaryOfKeyDataRowFields

    if (project[summaryOfKeyDataNotApplicableFields[crtSection]]) {
      updatedErrors = omit(updatedErrors, [section])
      return
    }

    const rows: Record<string, any>[] = project[crtSection] ?? []

    updatedErrors = {
      ...updatedErrors,
      [section]: isEmpty(rows)
        ? [submitRequiredMessage]
        : map(rows, (row, rowIndex) => {
            const prevRowErrors = prevErrors[section]?.[rowIndex]

            const rowErrors = reduce(
              rowFields,
              (acc, field) => setRequiredError(acc, field, row[field]),
              isPlainObject(prevRowErrors) ? prevRowErrors : {},
            )

            return crtSection === 'alternative_technologies'
              ? setSameSubstanceError(rowErrors, row)
              : rowErrors
          }),
    }
  })

  return normalizeErrors(updatedErrors)
}

export const groupSummaryOfKeyDataErrors = (
  errors: Record<string, any>,
  projectId: number,
) => {
  const crtProjectErrors = errors[projectId]

  if (!crtProjectErrors) {
    return errors
  }

  const projectErrors = crtProjectErrors[0].errors
  const groupedErrors = {
    general: pick(projectErrors, [
      'funds_disbursed',
      'actual_date_of_completion',
    ]),
    alternative_technologies: pick(projectErrors, 'alternative_technologies'),
    enterprises: pick(projectErrors, 'enterprises'),
    equipments: pick(projectErrors, 'equipments'),
  }

  return groupedErrors
}

export const formatImpactIndicatorValue = (
  dataType: PCRImpactIndicatorType['data_type'],
  value: PCRImpactIndicatorType['value'],
) => {
  if (isNil(value) || value === '') {
    return ''
  }

  if (dataType === 'boolean') {
    return value ? 'Yes' : 'No'
  }

  return getFormattedNumericValue(String(value), dataType === 'decimal' ? 2 : 0)
}

export const getImpactIndicatorSource = ({
  value,
  prefilled_value,
}: PCRImpactIndicatorType) => {
  const hasValue = !isNil(value) && value !== ''

  if (isNil(prefilled_value)) {
    return hasValue ? 'edited' : null
  }

  const isPrefilled = hasValue && Number(value) === Number(prefilled_value)

  return isPrefilled ? 'prefilled' : 'edited'
}

const buildImpactIndicatorPayload = ({
  field,
  data_type,
  value,
}: PCRImpactIndicatorType) => ({
  field,
  value:
    isNil(value) || value === ''
      ? null
      : data_type === 'boolean'
        ? value
        : Number(value),
})

const nestedPayloadKeys = flatMap(values(pcrSectionPayloadKeys))

export const pickSectionPayload = (
  data: Record<string, any>,
  section: string,
) =>
  section === 'overview'
    ? omit(data, nestedPayloadKeys)
    : pick(data, pcrSectionPayloadKeys[section] ?? [])

export const getSectionDataKeys = (section: string) =>
  pcrSectionDataKeys[section] ?? [section]

export const getFormData = (
  pcrDefaultData: ReturnType<typeof useGetPCRDefaults>,
  PCRData: PCRData,
  metaProjectId: number,
  ratingOptions: OptionsType[],
  section?: string,
) => {
  const {
    overview,
    results_assessment,
    delay_causes,
    learned_lessons,
    future_project_recommendations,
    gender_mainstreaming,
    sdgs_contribution,
    supporting_evidences,
  } = PCRData

  const overviewPrefilledData = {
    ...pick(pcrDefaultData.data, [
      'project_date_approved',
      'project_date_completion',
    ]),
    decision_ids: pcrDefaultData.data?.decisions,
  }

  const overviewData = {
    ...overview,
    rating_explanation_other:
      overview.rating === getOtherOptionId(ratingOptions)
        ? overview.rating_explanation_other
        : null,
    completed_by_date: overview.completed_by_date || null,
  }

  const filteredSummaryOfKeyData = map(
    filter(PCRData.summary_of_key_data, isProjectSent),
    buildPCRProjectPayload,
  )

  const resultsAssessmentData = formatAgencyData<PCRResultsAssessmentData>(
    results_assessment,
    'overall_assessment_highlights',
  )

  const causesOfDelayData = map(
    formatAgencyData<PCRCausesOfDelayData>(delay_causes, cdField),
    (cluster) => omit(cluster, 'uid'),
  )

  const projectRecommendationsData =
    formatAgencyData<PCRProjectRecommendationsData>(
      future_project_recommendations,
      'recommendations',
    )

  const genderMainstreamingsData = formatAgencyData<PCRGenderMainstreamingData>(
    gender_mainstreaming,
    'gender_mainstreamings',
  )
  const sdgsContributionData = map(
    filter(sdgs_contribution, isSdgInPayload),
    (sdg) =>
      sdg.sdg_applying
        ? { ...sdg, sdg_not_applying_explanation: '' }
        : { ...sdg, goals: [] },
  )

  const formattedSupportingEvidence =
    formatAgencyData<PCRSupportingEvidencesData>(
      supporting_evidences,
      'evidences',
    ) as FormattedSupportingEvidencesData[]

  const supportingEvidencesData = map(formattedSupportingEvidence, (evidence) =>
    omit(evidence, 'file'),
  )

  const payload = {
    meta_project_id: metaProjectId,
    ...overviewPrefilledData,
    ...overviewData,
    impact_indicators: map(
      filter(PCRData.impact_indicators, 'editable'),
      buildImpactIndicatorPayload,
    ),
    pcr_projects: filteredSummaryOfKeyData,
    overall_assessment_highlights: resultsAssessmentData,
    delay_causes: causesOfDelayData,
    learned_lessons,
    future_project_recommendations: projectRecommendationsData,
    gender_mainstreamings: genderMainstreamingsData,
    sustainable_development_goals: sdgsContributionData,
    supporting_evidences: supportingEvidencesData,
  }

  const metadata = section ? pickSectionPayload(payload, section) : payload
  const formData = new FormData()
  formData.append('metadata', JSON.stringify(metadata))

  if (!section || section === supportingEvidencesField) {
    formattedSupportingEvidence.forEach((evidence) => {
      formData.append('files', evidence.file)
    })
  }

  return formData
}

const errorSections = [
  'overview',
  'summary_of_key_data',
  'results_assessment',
  'delay_causes',
  'learned_lessons',
  'gender_mainstreaming',
  'sdgs_contribution',
  'supporting_evidences',
]

export const isSubmitPCRDisabled = (errors: Record<string, any>) =>
  some(errorSections, (section) =>
    hasErrorMessage(errors[section], [
      submitRequiredMessage,
      notApprovedProjectMessage,
    ]),
  )

export const formatDate = (date: string | null | undefined) =>
  date ? dayjs(date).format('DD/MM/YYYY') : ''

export const formatNumberProjectValue = (
  value: null | number | string | undefined,
  minDigits?: number,
  maxDigits?: number,
) => formatNumberValue(value ?? null, minDigits, maxDigits) ?? ''

export const getComputedFields = (
  crtProject: Record<string, any> | undefined,
  draftSummaryData: PCRSummaryOfKeyDataType | null,
) => {
  if (!crtProject) {
    return {
      planned_duration: 0,
      actual_duration: 0,
      delay: 0,
    }
  }

  const dateApproved = crtProject.date_approved ?? null
  const plannedCompletionDate = crtProject.planned_date_of_completion || null
  const actualCompletionDate =
    draftSummaryData?.actual_date_of_completion || null

  const plannedDuration =
    getProjectDuration({
      project_start_date: dateApproved,
      project_end_date: plannedCompletionDate,
    }) ?? 0
  const actualDuration =
    getProjectDuration({
      project_start_date: dateApproved,
      project_end_date: actualCompletionDate,
    }) ?? 0

  return {
    planned_duration: Number(plannedDuration),
    actual_duration: Number(actualDuration),
    delay: Number(actualDuration) - Number(plannedDuration),
  }
}

export const getFundingClassname = (index: number, isTotal: boolean) =>
  cx(
    'rounded-lg border-0 border-b-[3px] border-solid border-[#e5e7eb] bg-white p-4',
    {
      'shadow-[-3px_0_4px_-1px_#00000022,3px_0_4px_-1px_#00000022]':
        index === 0,
      'shadow-[-3px_0_12px_-1px_#00000022,3px_0_12px_-1px_#00000022]':
        index !== 0 && !isTotal,
      '!bg-[#F5FF8033] shadow-[-3px_0_7px_-1px_#00000015,3px_0_7px_-1px_#00000015,0_8px_24px_-2px_#00000044]':
        isTotal,
    },
  )

export const getValueClassName = (value: string) => ({
  '!bg-[#e0f0e6] !text-[#0c4b27] !border-[#b3dec5]': value === 'Yes',
  '!bg-[#fbe5e4] !text-[#8c2626] !border-[#f0cdcc]': value === 'No',
  '!bg-[#edf1f4] !text-[#424d54] !border-[#d9dde0]': value === 'N/A',
})

export const getEnterpriseAddresses = (
  summaryOfKeyData: PCRSummaryOfKeyDataType[] | undefined,
) =>
  uniq(
    compact(
      flatMap(summaryOfKeyData, (entry) =>
        entry.enterprises_not_applicable
          ? []
          : map(entry.enterprises, (enterprise) => enterprise.address?.trim()),
      ),
    ),
  ).join(', ')

const isMessageList = (value: unknown): value is string[] =>
  Array.isArray(value) && value.length > 0 && value.every(isString)

export const getGeneralErrorMessage = (data: any): string | undefined => {
  const message = data?.error ?? data?.detail ?? data?.non_field_errors

  if (isString(message) && message) {
    return message
  }

  return isMessageList(message) ? message.join(' ') : undefined
}

export const keepFormMessages = (errors: unknown): unknown => {
  if (Array.isArray(errors)) {
    return errors.every(isString)
      ? errors.filter(
          (message) =>
            message === submitRequiredMessage ||
            message === sameSubstanceMessage,
        )
      : errors.map(keepFormMessages)
  }

  return isPlainObject(errors)
    ? omitBy(
        mapValues(errors as Record<string, unknown>, keepFormMessages),
        (value) =>
          Array.isArray(value) &&
          value.every((item) => isPlainObject(item) && isEmpty(item)),
      )
    : errors
}

export const keepSectionFormMessages = (
  errors: Record<string, any>,
  section?: string,
) => {
  if (!section) {
    return keepFormMessages(errors) as Record<string, any>
  }

  const sectionErrors = pickSectionPayload(errors, section)

  return {
    ...omit(errors, keys(sectionErrors)),
    ...(keepFormMessages(sectionErrors) as Record<string, any>),
  }
}

export const mergeSaveErrors = (
  errors: Record<string, any>,
  saveErrors: Record<string, any>,
  section?: string,
) =>
  mergeWith(
    {},
    keepSectionFormMessages(errors, section),
    saveErrors,
    (value: unknown, saveValue: unknown) => {
      if (isMessageList(saveValue)) {
        return isMessageList(value) ? uniq([...value, ...saveValue]) : saveValue
      }

      if (isMessageList(value)) {
        return saveValue
      }

      return undefined
    },
  )

export const getPcrHiddenFilters = (view: PCRFiltersViewType) =>
  view === 'projects'
    ? [
        'pcr_status',
        'pcr_submission_date_after',
        'pcr_submission_date_before',
        'pcr_submission_year',
      ]
    : ['pcr_due', 'ad_hoc_pcr']

export const isProjectNotApproved = (project?: ProjectType) =>
  !!project?.submission_status && project.submission_status !== 'Approved'

const getLangFromHTML = (html: string) => {
  if (!html) {
    return null
  }

  const doc = new DOMParser().parseFromString(html, 'text/html')

  return (
    doc.documentElement.getAttribute('lang') ||
    doc.body.getAttribute('lang') ||
    null
  )
}

const getNumberSeparators = (lang?: string) => {
  try {
    const formattedNumber = new Intl.NumberFormat(lang).formatToParts(1234567.8)

    return {
      group: formattedNumber.find(({ type }) => type === 'group')?.value ?? ',',
      decimal:
        formattedNumber.find(({ type }) => type === 'decimal')?.value ?? '.',
    }
  } catch {
    return { group: ',', decimal: '.' }
  }
}

const getPastedNumber = (clipboardData: DataTransfer) => {
  const text = clipboardData.getData('text')
  const lang = getLangFromHTML(clipboardData.getData('text/html')) ?? undefined
  const separators = getNumberSeparators(lang)

  return text
    .replace(/\s/g, '')
    .replaceAll(separators.group, '')
    .replace(separators.decimal, '.')
}

export const getNumberPasteHandler =
  (setValue: (value: string) => void) =>
  (event: ClipboardEvent<HTMLInputElement>) => {
    event.preventDefault()

    const input = event.currentTarget
    const start = input.selectionStart ?? 0
    const end = input.selectionEnd ?? input.value.length

    setValue(
      input.value.slice(0, start) +
        getPastedNumber(event.clipboardData) +
        input.value.slice(end),
    )
  }

export const getSubstanceClassName = (substance: string) => {
  const isHCFC = substance.startsWith('HCFC')
  const isHFC = substance.startsWith('HFC')

  return cx({
    'rounded-full border border-solid px-3 py-0.5 font-medium': !!substance,
    'border-transparent bg-[#e6d7f8] text-[#6b4f9e]': isHCFC,
    'border-transparent bg-[#e6f0f4] text-[#4a7189]': isHFC,
    'border-current': !!substance && !isHCFC && !isHFC,
  })
}

export const getHistoryUserName = ({ user }: PCRHistoryItem) =>
  [user?.first_name, user?.last_name].filter(Boolean).join(' ') ||
  user?.username
