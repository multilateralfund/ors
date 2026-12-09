import { useContext, useEffect } from 'react'

import Loading from '@ors/components/theme/Loading/Loading'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import PCRRecoveryDialog from '../PCRSubmission/PCRRecoveryDialog'
import PCRHeader from '../PCRSubmission/PCRHeader'
import PCRForm from '../PCRSubmission/PCRForm'
import { initialOverviewData } from '../constants'
import { PCROverviewData } from '../interfaces'
import { hasPCRProjectData } from '../utils'
import useVisibilityChange from '@ors/hooks/useVisibilityChange'

import { groupBy, keyBy, keys, map, pick, uniqueId } from 'lodash'
import { Redirect, useParams } from 'wouter'

const PCREditWrapper = () => {
  const { pcr_id, project_id } = useParams<Record<string, string>>()
  const {
    pcr,
    pcrMetaproject,
    agencyIds,
    setPCRData,
    updatedSections,
    clearUpdatedSections,
  } = useContext(PCRDataContext)
  const { data } = pcrMetaproject

  const loading = pcr.loading || pcrMetaproject.loading || !pcr.loaded

  const groupDataByAgency = (data: Record<string, any>) =>
    groupBy(data, 'agency_id')

  useEffect(() => {
    const pcrData = pcr.data
    if (!pcrData) {
      return
    }

    const groupedActivities = groupDataByAgency(
      pcrData.overall_assessment_highlights,
    )
    const resultsAssessment = map(agencyIds, (agency_id) => ({
      agency_id,
      overall_assessment_highlights: groupedActivities[agency_id] ?? [],
    }))

    const groupedDelayCauses = groupDataByAgency(pcrData.delay_causes)

    const delayCauses = map(agencyIds, (agency_id) => ({
      agency_id,
      delay_clusters: map(
        groupedDelayCauses[agency_id],
        ({ delay_cluster_id, root_causes_of_delay }) => ({
          uid: uniqueId('delay-cluster-'),
          delay_cluster_id,
          root_causes_of_delay: map(
            root_causes_of_delay,
            ({
              root_cause_id,
              description_roots_causes_of_delay,
              action_taken,
            }) => ({
              root_cause_id,
              description_roots_causes_of_delay,
              action_taken,
            }),
          ),
        }),
      ),
    }))

    const lessonsLearnedByAgency = keyBy(pcrData.learned_lessons, 'agency_id')

    const lessonsLearned = map(agencyIds, (agency_id) => ({
      agency_id,
      lessons: map(
        lessonsLearnedByAgency[agency_id]?.lessons,
        ({ lesson_id, description }) => ({ lesson_id, description }),
      ),
    }))

    const groupedRecommendations = groupDataByAgency(
      pcrData.future_project_recommendations,
    )
    const projectRecommendations = map(agencyIds, (agency_id) => ({
      agency_id,
      recommendations: groupedRecommendations[agency_id] ?? [],
    }))

    const groupedGenderMainstreamings = groupDataByAgency(
      pcrData.gender_mainstreamings,
    )

    const genderMainstreamings = map(agencyIds, (agency_id) => ({
      agency_id,
      gender_mainstreamings: groupedGenderMainstreamings[agency_id] ?? [],
    }))

    const groupedSdgsContribution = groupDataByAgency(
      pcrData.sustainable_development_goals,
    )
    const sdgsContribution = map(agencyIds, (agency_id) => {
      const sdg = groupedSdgsContribution[agency_id]?.[0]

      return {
        agency_id,
        sdg_applying: sdg?.sdg_applying ?? true,
        sdg_not_applying_explanation: sdg?.sdg_not_applying_explanation ?? '',
        goals: sdg?.goals ?? [],
      }
    })

    const groupedSupportingEvidences = groupDataByAgency(
      pcrData.supporting_evidences,
    )
    const supportingEvidences = map(agencyIds, (agency_id) => ({
      agency_id,
      evidences: map(groupedSupportingEvidences[agency_id], (evidence) => ({
        ...evidence,
        link: evidence.file,
      })),
    }))

    setPCRData((prevData) => ({
      ...prevData,
      overview: pick(pcrData, keys(initialOverviewData)) as PCROverviewData,
      impact_indicators: pcrData.impact_indicators ?? [],
      summary_of_key_data: pcrData.pcr_projects.map((pcrProject) => {
        const projectData = {
          project_id: pcrProject.project_id,
          funds_disbursed: pcrProject.funds_disbursed ?? '',
          actual_date_of_completion: pcrProject.actual_date_of_completion ?? '',
          alternative_technologies: pcrProject.alternative_technologies ?? [],
          alternative_technologies_not_applicable:
            !!pcrProject.alternative_technologies_not_applicable,
          enterprises: pcrProject.enterprises ?? [],
          enterprises_not_applicable: !!pcrProject.enterprises_not_applicable,
          equipments: pcrProject.equipments ?? [],
          equipments_not_applicable: !!pcrProject.equipments_not_applicable,
        }

        return { ...projectData, hasSavedData: hasPCRProjectData(projectData) }
      }),
      results_assessment: resultsAssessment,
      delay_causes: delayCauses,
      learned_lessons: lessonsLearned,
      future_project_recommendations: projectRecommendations,
      gender_mainstreaming: genderMainstreamings,
      sdgs_contribution: sdgsContribution,
      supporting_evidences: supportingEvidences,
    }))
    clearUpdatedSections()
  }, [clearUpdatedSections, pcr.data, agencyIds, setPCRData])

  useVisibilityChange(updatedSections.size > 0)

  if (!loading && !data?.pcr_id) {
    return <Redirect to="/pcr" />
  }

  if (pcr.data && !pcr.data.editable) {
    return <Redirect to={`/pcr/${project_id}/${pcr_id}`} />
  }

  return (
    <>
      <Loading
        className="!fixed bg-action-disabledBackground"
        active={loading}
      />
      {!loading && !!pcr.data && <PCRRecoveryDialog />}
      <PCRHeader mode="edit" />
      <PCRForm mode="edit" />
    </>
  )
}

export default PCREditWrapper
