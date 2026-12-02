import {
  PropsWithChildren,
  SetStateAction,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'

import { useGetPCRDefaults } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRDefaults'
import { useGetPCRVersions } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRVersions'
import { useGetPCRProject } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRProject'
import { useGetPCR } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCR'
import {
  initialOverviewData,
  summaryOfKeyDataField,
  ppField,
  delayField,
  cdField,
  llField,
  prField,
  sdgsContributionField,
  sdgsField,
  sdgAgencyErrorsField,
  agencyErrorsField,
  submitRequiredMessage,
  supportingEvidencesField,
  evidencesField,
} from '@ors/components/manage/Blocks/PCR/constants'
import {
  PCRData,
  PCRProjectResponse,
  PCRRecoveryData,
  PCRAlternativeTechnologyType,
  PCRResultsAssessmentData,
  PCRCausesOfDelayData,
  PCRGenderMainstreamingData,
  PCRProjectRecommendationsData,
  PCRSdgsData,
  PCRSupportingEvidencesData,
} from '@ors/components/manage/Blocks/PCR/interfaces'
import {
  formatAgencyData,
  formatOptions,
  alignSummaryOfKeyDataErrors,
  mergeSaveErrors,
  alignSdgsErrors,
  isAlternativeTechnologySent,
  isEnterpriseSent,
} from '@ors/components/manage/Blocks/PCR/utils'
import PCRDataContext from './PCRDataContext'
import { useUpdatedFields } from '../Projects/UpdatedFieldsContext'
import useApi from '@ors/hooks/useApi'
import storage from '@ors/storage'
import { ApiSubstance } from '@ors/types/api_substances'

import { useParams } from 'wouter'
import {
  compact,
  filter,
  flatMap,
  forEach,
  groupBy,
  isEmpty,
  isEqual,
  keys,
  map,
  mergeWith,
  omit,
  pick,
  reduce,
  uniq,
  uniqueId,
  uniqWith,
} from 'lodash'

const getRecoveryData = (
  data: PCRData,
  removedEntries: Record<string, any>,
): PCRRecoveryData => ({
  data: {
    ...data,
    supporting_evidences: map(data.supporting_evidences, (agencyData) => ({
      ...agencyData,
      evidences: filter(
        agencyData.evidences,
        (evidence) => !(evidence.file instanceof File),
      ),
    })),
  },
  removedEntries,
})

const renewDelayClusterUids = ({
  data,
  removedEntries,
}: PCRRecoveryData): PCRRecoveryData => {
  const uids: Record<string, string> = {}

  const delayCauses = map(data.delay_causes, (agencyData) => ({
    ...agencyData,
    delay_clusters: map(agencyData.delay_clusters, (cluster) => {
      const uid = uniqueId('delay-cluster-')

      if (cluster.uid) {
        uids[cluster.uid] = uid
      }

      return { ...cluster, uid }
    }),
  }))

  return {
    data: { ...data, delay_causes: delayCauses },
    removedEntries: reduce(
      removedEntries,
      (acc: Record<string, any>, entry, key) => {
        const [prefix, uid, ...rest] = key.split(':')

        if (prefix !== 'delay') {
          acc[key] = entry
        } else if (uids[uid]) {
          acc[[prefix, uids[uid], ...rest].join(':')] = entry
        }

        return acc
      },
      {},
    ),
  }
}

const omitDelayClusterUids = (data: PCRData) => ({
  ...data,
  delay_causes: map(data.delay_causes, (agencyData) => ({
    ...agencyData,
    delay_clusters: map(agencyData.delay_clusters, (cluster) =>
      omit(cluster, 'uid'),
    ),
  })),
})

const PCRDataProvider = (props: PropsWithChildren) => {
  const { children } = props

  const { pcr_id, project_id } = useParams<Record<string, string>>()
  const pcrDefaultData = useGetPCRDefaults(project_id, pcr_id)
  const pcr = useGetPCR(pcr_id)
  const pcrVersions = useGetPCRVersions(pcr_id)

  const pcrMetaproject = useGetPCRProject(project_id)
  const { data: metaproject } = pcrMetaproject
  const projects = metaproject?.projects ?? []

  const agencyIds = useMemo(
    () =>
      uniq(
        compact([metaproject?.lead_agency_id, ...map(projects, 'agency_id')]),
      ),
    [metaproject],
  )

  const { addUpdatedField, clearUpdatedFields } = useUpdatedFields()

  const [PCRData, setPCRDataNoFieldTracking] = useState<PCRData>({
    overview: initialOverviewData,
    impact_indicators: [],
    summary_of_key_data: [],
    results_assessment: [],
    delay_causes: [],
    learned_lessons: [],
    future_project_recommendations: [],
    gender_mainstreaming: [],
    sdgs_contribution: [],
    supporting_evidences: [],
  })
  const [initialErrors, setInitialErrors] = useState({})

  const setErrors = useCallback(
    (updater: any, section?: string) => {
      if (typeof updater === 'function') {
        setInitialErrors(updater)
        return
      }

      const saveErrors = alignSdgsErrors(
        alignSummaryOfKeyDataErrors(updater, PCRData.summary_of_key_data),
        PCRData.sdgs_contribution,
      )

      setInitialErrors((prevErrors: Record<string, any>) =>
        mergeSaveErrors(prevErrors, saveErrors, section),
      )
    },
    [PCRData.summary_of_key_data, PCRData.sdgs_contribution],
  )

  const [updatedSections, setUpdatedSections] = useState<Set<string>>(new Set())
  const isUserInputRef = useRef(false)
  const prevPCRDataRef = useRef(PCRData)

  useEffect(() => {
    const prevData = prevPCRDataRef.current
    prevPCRDataRef.current = PCRData

    if (!isUserInputRef.current) {
      return
    }
    isUserInputRef.current = false

    const changedKeys = filter(
      keys(PCRData) as (keyof PCRData)[],
      (key) => PCRData[key] !== prevData[key],
    )

    if (changedKeys.length > 0) {
      setUpdatedSections((prev) => new Set([...prev, ...changedKeys]))
    }
  }, [PCRData])

  useEffect(() => {
    if (updatedSections.size > 0) {
      addUpdatedField('pcr')
    } else {
      clearUpdatedFields()
    }
  }, [updatedSections, addUpdatedField, clearUpdatedFields])

  const clearUpdatedSections = useCallback((sections?: string[]) => {
    setUpdatedSections((prev) =>
      sections
        ? new Set([...prev].filter((key) => !sections.includes(key)))
        : new Set(),
    )
  }, [])

  const setPCRData = useCallback(
    (updater: SetStateAction<PCRData>, fieldName?: string) => {
      if (fieldName) {
        isUserInputRef.current = true
      }

      setPCRDataNoFieldTracking((prevData) =>
        typeof updater === 'function'
          ? (updater as (prev: PCRData) => PCRData)(prevData)
          : updater,
      )
    },
    [],
  )

  const removedEntriesRef = useRef<Record<string, any>>({})

  useEffect(() => {
    removedEntriesRef.current = {}
  }, [pcr_id, project_id])

  const stashRemovedEntry = useCallback((key: string, entry: any) => {
    removedEntriesRef.current[key] = entry
  }, [])

  const retrieveRemovedEntry = useCallback((key: string) => {
    const entry = removedEntriesRef.current[key]
    delete removedEntriesRef.current[key]

    return entry
  }, [])

  const recoveryKey = pcr_id
    ? `PCR_RECOVERY_${pcr_id}`
    : `PCR_RECOVERY_CREATE_${project_id}`
  const hasRecoveryDataRef = useRef(false)

  useEffect(() => {
    if (updatedSections.size > 0) {
      hasRecoveryDataRef.current = true

      storage.updateLocalStorage(
        recoveryKey,
        getRecoveryData(PCRData, removedEntriesRef.current),
      )
    } else if (hasRecoveryDataRef.current) {
      hasRecoveryDataRef.current = false
      storage.clearLocalStorage(recoveryKey)
    }
  }, [PCRData, updatedSections, recoveryKey])

  const loadRecoveryData = useCallback((): PCRRecoveryData | undefined => {
    const recovery = storage.loadLocalStorage(recoveryKey)

    return recovery?.data ? recovery : undefined
  }, [recoveryKey])

  const clearRecoveryData = useCallback(() => {
    hasRecoveryDataRef.current = false
    storage.clearLocalStorage(recoveryKey)
  }, [recoveryKey])

  const restoreRecoveryData = useCallback(
    (recovery: PCRRecoveryData) => {
      const { data, removedEntries } = renewDelayClusterUids(recovery)
      const recoveredData = omitDelayClusterUids(data)
      const currentData = omitDelayClusterUids(PCRData)

      removedEntriesRef.current = removedEntries

      setPCRDataNoFieldTracking(data)
      setUpdatedSections(
        new Set(
          filter(
            keys(data) as (keyof PCRData)[],
            (key) => !isEqual(recoveredData[key], currentData[key]),
          ),
        ),
      )
    },
    [PCRData],
  )

  const formatSummaryOfKeyData = (errors: Record<string, any[]>) => {
    const summaryOfKeyData = PCRData.summary_of_key_data || []

    const projectErrors = map(summaryOfKeyData, (data, index) => ({
      project_id: data.project_id,
      errors: errors?.[summaryOfKeyDataField]?.[index] ?? {},
    }))

    return { [summaryOfKeyDataField]: groupBy(projectErrors, 'project_id') }
  }

  const getEmptyAgencyErrors = (data: any[] = [], field: string) =>
    reduce(
      data,
      (acc: Record<string, any[]>, entry) =>
        isEmpty(entry[field])
          ? {
              ...acc,
              [entry.agency_id]: [
                {
                  agency_id: entry.agency_id,
                  errors: { [field]: [submitRequiredMessage] },
                },
              ],
            }
          : acc,
      {},
    )

  const formatResultsAssessmentErrors = (errors: Record<string, any[]>) => {
    const resultsAssessmentData = formatAgencyData<PCRResultsAssessmentData>(
      PCRData.results_assessment || [],
      'overall_assessment_highlights',
    )

    const agenciesErrors = map(resultsAssessmentData, (data, index) => ({
      agency_id: data.agency_id,
      errors: errors?.overall_assessment_highlights?.[index] ?? {},
    }))

    return {
      overall_assessment_highlights: groupBy(agenciesErrors, 'agency_id'),
      [agencyErrorsField]: getEmptyAgencyErrors(
        PCRData.results_assessment,
        'overall_assessment_highlights',
      ),
    }
  }

  const formatCausesOfDelayErrors = (errors: Record<string, any[]>) => {
    const dcData = formatAgencyData<PCRCausesOfDelayData>(
      PCRData.delay_causes || [],
      cdField,
    )

    const agenciesErrors = map(dcData, (data, index) => ({
      agency_id: data.agency_id,
      errors: errors?.[delayField]?.[index] ?? {},
    }))

    return {
      [cdField]: groupBy(agenciesErrors, 'agency_id'),
      [agencyErrorsField]: getEmptyAgencyErrors(PCRData.delay_causes, cdField),
    }
  }

  const formatLessonsLearnedErrors = (errors: Record<string, any[]>) => {
    const agenciesErrors = flatMap(
      PCRData.learned_lessons || [],
      (data, index) =>
        map(data[llField], (_, llIndex) => ({
          agency_id: data.agency_id,
          errors: errors?.learned_lessons?.[index]?.[llField]?.[llIndex] ?? {},
        })),
    )

    return { [llField]: groupBy(agenciesErrors, 'agency_id') }
  }

  const formatProjectRecommendationsErrors = (
    errors: Record<string, any[]>,
  ) => {
    const prData = formatAgencyData<PCRProjectRecommendationsData>(
      PCRData.future_project_recommendations || [],
      prField,
    )

    const agenciesErrors = map(prData, (data, index) => ({
      agency_id: data.agency_id,
      errors: errors?.future_project_recommendations?.[index] ?? {},
    }))

    return { [prField]: groupBy(agenciesErrors, 'agency_id') }
  }

  const formatGenderMainstreamingErrors = (errors: Record<string, any[]>) => {
    const genderMainstreamingData =
      formatAgencyData<PCRGenderMainstreamingData>(
        PCRData.gender_mainstreaming || [],
        ppField,
      )

    const agenciesErrors = map(genderMainstreamingData, (data, index) => ({
      agency_id: data.agency_id,
      errors: errors?.[ppField]?.[index] ?? {},
    }))

    return {
      [ppField]: groupBy(agenciesErrors, 'agency_id'),
      [agencyErrorsField]: getEmptyAgencyErrors(
        PCRData.gender_mainstreaming,
        ppField,
      ),
    }
  }

  const formatSDGsErrors = (errors: Record<string, any[]>) => {
    const pcrSdgs = PCRData.sdgs_contribution || []

    const formattedErrors = reduce(
      pcrSdgs,
      (acc: Record<string, any>[], entry, index) => {
        forEach(entry[sdgsField] as object[], (_, subEntryIndex) => {
          const crtAgencyErrors = errors?.[sdgsContributionField]?.[index]

          acc.push(
            entry.sdg_applying
              ? (crtAgencyErrors?.[sdgsField]?.[subEntryIndex] ?? {})
              : {},
          )
        })

        return acc
      },
      [],
    )

    const sdgsData = formatAgencyData<PCRSdgsData>(pcrSdgs, sdgsField)

    const agenciesErrors = map(sdgsData, (data, index) => ({
      agency_id: data.agency_id,
      errors: formattedErrors?.[index] ?? {},
    }))

    const agencyLevelErrors = reduce(
      pcrSdgs,
      (acc: Record<string, any[]>, entry, index) => {
        const crtAgencyErrors = {
          ...omit(
            errors?.[sdgsContributionField]?.[index],
            entry.sdg_applying
              ? [sdgsField, 'sdg_not_applying_explanation']
              : sdgsField,
          ),
          ...(entry.sdg_applying &&
            isEmpty(entry[sdgsField]) && {
              [sdgsField]: [submitRequiredMessage],
            }),
        }

        if (!isEmpty(crtAgencyErrors)) {
          acc[entry.agency_id] = [
            { agency_id: entry.agency_id, errors: crtAgencyErrors },
          ]
        }

        return acc
      },
      {},
    )

    return {
      [sdgsContributionField]: groupBy(agenciesErrors, 'agency_id'),
      [sdgAgencyErrorsField]: agencyLevelErrors,
    }
  }

  const formatEvidencesErrors = (errors: Record<string, any[]>) => {
    const evidencesData = formatAgencyData<PCRSupportingEvidencesData>(
      PCRData.supporting_evidences || [],
      evidencesField,
    )

    const agenciesErrors = map(evidencesData, (data, index) => ({
      agency_id: data.agency_id,
      errors: errors?.[supportingEvidencesField]?.[index] ?? {},
    }))

    return {
      [supportingEvidencesField]: groupBy(agenciesErrors, 'agency_id'),
      [agencyErrorsField]: getEmptyAgencyErrors(
        PCRData.supporting_evidences,
        evidencesField,
      ),
    }
  }

  const groupErrors = (errors: Record<string, any[]>) => {
    const overviewFields = keys(initialOverviewData)
    const overviewErrors = pick(errors, overviewFields)
    const summaryOfKeyDataErrors = formatSummaryOfKeyData(
      pick(errors, summaryOfKeyDataField),
    )
    const resultsAssessmentErrors = formatResultsAssessmentErrors(
      pick(errors, 'overall_assessment_highlights'),
    )
    const causesOfDelayErrors = formatCausesOfDelayErrors(
      pick(errors, delayField),
    )
    const lessonsLearnedErrors = formatLessonsLearnedErrors(
      pick(errors, 'learned_lessons'),
    )
    const projectRecommendationsErrors = formatProjectRecommendationsErrors(
      pick(errors, 'future_project_recommendations'),
    )
    const genderMainstreamingErrors = formatGenderMainstreamingErrors(
      pick(errors, ppField),
    )
    const sdgsErrors = formatSDGsErrors(pick(errors, sdgsContributionField))
    const evidencesErrors = formatEvidencesErrors(
      pick(errors, supportingEvidencesField),
    )

    return {
      overview: {
        ...overviewErrors,
        ...(errors.impact_indicators as unknown as Record<string, string[]>),
      },
      summary_of_key_data: summaryOfKeyDataErrors,
      results_assessment: resultsAssessmentErrors,
      delay_causes: causesOfDelayErrors,
      learned_lessons: {
        ...lessonsLearnedErrors,
        ...projectRecommendationsErrors,
        [agencyErrorsField]: mergeWith(
          getEmptyAgencyErrors(PCRData.learned_lessons, llField),
          getEmptyAgencyErrors(PCRData.future_project_recommendations, prField),
          (lessonsErrors, recommendationsErrors) =>
            lessonsErrors && [...lessonsErrors, ...recommendationsErrors],
        ),
      },
      gender_mainstreaming: genderMainstreamingErrors,
      sdgs_contribution: sdgsErrors,
      supporting_evidences: evidencesErrors,
    }
  }

  const sdgsApplying = map(PCRData.sdgs_contribution, 'sdg_applying').join()
  const entriesCount = JSON.stringify(
    map(
      [
        [PCRData.results_assessment, 'overall_assessment_highlights'],
        [PCRData.delay_causes, cdField],
        [PCRData.learned_lessons, llField],
        [PCRData.future_project_recommendations, prField],
        [PCRData.gender_mainstreaming, ppField],
        [PCRData.sdgs_contribution, sdgsField],
        [PCRData.supporting_evidences, evidencesField],
      ] as [any[], string][],
      ([data, field]) => map(data, (entry) => entry[field]?.length),
    ),
  )

  const errors = useMemo(
    () => groupErrors(initialErrors),
    [initialErrors, sdgsApplying, entriesCount],
  )

  const summaryOfKeyData: PCRProjectResponse[] = isEmpty(
    PCRData.summary_of_key_data,
  )
    ? (pcr.data?.pcr_projects ?? [])
    : PCRData.summary_of_key_data

  const fundsByAgency = useMemo(() => {
    const {
      projectAgencyMap,
      mlf_funding_approved,
      total_mlf_funding_approved,
    } = reduce(
      projects,
      (acc, project) => {
        const agencyId = project.agency_id

        acc.projectAgencyMap[project.id] = agencyId

        const fundsApproved = Number(project.funds_approved || 0)

        acc.mlf_funding_approved[agencyId] =
          (acc.mlf_funding_approved[agencyId] || 0) + fundsApproved

        acc.total_mlf_funding_approved += fundsApproved

        return acc
      },
      {
        projectAgencyMap: {} as Record<number, number>,
        mlf_funding_approved: {} as Record<number, number>,
        total_mlf_funding_approved: 0,
      },
    )

    const {
      mlf_funding_disbursed,
      total_mlf_funding_disbursed,
      total_number_of_enterprises,
      alternative_technologies,
    } = reduce(
      summaryOfKeyData,
      (acc, entry) => {
        const agencyId = projectAgencyMap[entry.project_id]

        const fundsDisbursed = Number(entry.funds_disbursed || 0)

        if (agencyId) {
          acc.mlf_funding_disbursed[agencyId] =
            (acc.mlf_funding_disbursed[agencyId] || 0) + fundsDisbursed
        }

        acc.total_mlf_funding_disbursed += fundsDisbursed
        acc.total_number_of_enterprises += filter(
          entry.enterprises,
          isEnterpriseSent,
        ).length
        acc.alternative_technologies.push(
          ...uniqWith(
            filter(entry.alternative_technologies, isAlternativeTechnologySent),
            isEqual,
          ),
        )

        return acc
      },
      {
        mlf_funding_disbursed: {} as Record<number, number>,
        total_mlf_funding_disbursed: 0,
        total_number_of_enterprises: 0,
        alternative_technologies: [] as PCRAlternativeTechnologyType[],
      },
    )

    const { mlf_funding_returned, total_mlf_funding_returned } = reduce(
      mlf_funding_approved,
      (acc, fundsApproved, agencyId) => {
        const fundsReturned =
          fundsApproved - (mlf_funding_disbursed[Number(agencyId)] || 0)

        acc.mlf_funding_returned[Number(agencyId)] = fundsReturned
        acc.total_mlf_funding_returned += fundsReturned

        return acc
      },
      {
        mlf_funding_returned: {} as Record<number, number>,
        total_mlf_funding_returned: 0,
      },
    )

    return {
      mlf_funding_approved,
      mlf_funding_disbursed,
      mlf_funding_returned,
      total_mlf_funding_approved,
      total_mlf_funding_disbursed,
      total_mlf_funding_returned,
      total_number_of_enterprises,
      alternative_technologies,
    }
  }, [projects, summaryOfKeyData])

  const { data: ratings } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-report/rating/',
  })
  const ratingOptions = formatOptions(ratings)

  const { data: entities } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-report/entity/',
  })
  const entityOptions = formatOptions(entities)

  const { data: completedBy } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-report/completed-by/',
  })
  const completionReportDoneByOptions = formatOptions(completedBy)

  const { data: substances = [] } = useApi<ApiSubstance[]>({
    options: { withStoreCache: true },
    path: 'api/substances/',
  })

  const substanceOptions = useMemo(
    () =>
      [...(substances ?? [])]
        .sort((first, second) => first.name.localeCompare(second.name))
        .map((substance) => ({ ...substance, label: substance.name })),
    [substances],
  )

  const { data: delayClusterOptions } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-reports/delay-cluster-options/',
  })

  const { data: rootCauseOfDelayOptions } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-reports/root-causes-of-delay-options/',
  })

  const { data: lessonLearnedOptions } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-reports/learned-lesson-categories/',
  })

  const { data: sdgsOptions } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-report/goal/',
  })

  const { data: fileSectionOptions } = useApi({
    options: { withStoreCache: true },
    path: 'api/project-completion-report/supporting-evidence-section/',
  })

  const value = useMemo(
    () => ({
      pcr,
      pcrVersions,
      pcrMetaproject,
      agencyIds,
      pcrDefaultData,
      PCRData,
      setPCRData,
      updatedSections,
      clearUpdatedSections,
      errors,
      setErrors,
      stashRemovedEntry,
      retrieveRemovedEntry,
      loadRecoveryData,
      restoreRecoveryData,
      clearRecoveryData,
      fundsByAgency,
      ratingOptions,
      entityOptions,
      completionReportDoneByOptions,
      substanceOptions,
      delayClusterOptions,
      rootCauseOfDelayOptions,
      lessonLearnedOptions,
      sdgsOptions,
      fileSectionOptions,
    }),
    [
      pcr,
      pcrVersions,
      pcrMetaproject,
      agencyIds,
      pcrDefaultData,
      PCRData,
      setPCRData,
      updatedSections,
      clearUpdatedSections,
      errors,
      setErrors,
      stashRemovedEntry,
      retrieveRemovedEntry,
      loadRecoveryData,
      restoreRecoveryData,
      clearRecoveryData,
      fundsByAgency,
      ratingOptions,
      entityOptions,
      completionReportDoneByOptions,
      substanceOptions,
      delayClusterOptions,
      rootCauseOfDelayOptions,
      lessonLearnedOptions,
      sdgsOptions,
      fileSectionOptions,
    ],
  )

  return (
    <PCRDataContext.Provider value={value}>{children}</PCRDataContext.Provider>
  )
}

export default PCRDataProvider
