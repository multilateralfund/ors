import { createContext } from 'react'

import { useGetPCRDefaults } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRDefaults'
import { useGetPCRVersions } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRVersions'
import { useGetPCRProject } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCRProject'
import { useGetPCR } from '@ors/components/manage/Blocks/PCR/hooks/useGetPCR'
import {
  PCRFormData,
  PCROverviewProps,
  PCRRecoveryData,
  OptionsType,
} from '@ors/components/manage/Blocks/PCR/interfaces'
import { ApiSubstance } from '@ors/types/api_substances'

type PCRDataContextProps = PCRFormData & {
  errors: Record<string, any>
  setErrors: (updater: any, section?: string) => void
  updatedSections: Set<string>
  clearUpdatedSections: (sections?: string[]) => void
  stashRemovedEntry: (key: string, entry: any) => void
  retrieveRemovedEntry: (key: string) => any
  loadRecoveryData: () => PCRRecoveryData | undefined
  restoreRecoveryData: (recovery: PCRRecoveryData) => void
  clearRecoveryData: () => void
  pcrMetaproject: ReturnType<typeof useGetPCRProject>
  pcrDefaultData: ReturnType<typeof useGetPCRDefaults>
  pcr: ReturnType<typeof useGetPCR>
  pcrVersions: ReturnType<typeof useGetPCRVersions>
  agencyIds: number[]
  fundsByAgency: PCROverviewProps
  ratingOptions: OptionsType[]
  entityOptions: OptionsType[]
  completionReportDoneByOptions: OptionsType[]
  substanceOptions: (ApiSubstance & { label: string })[]
  delayClusterOptions: OptionsType[]
  rootCauseOfDelayOptions: OptionsType[]
  lessonLearnedOptions: OptionsType[]
  sdgsOptions: OptionsType[]
  fileSectionOptions: OptionsType[]
}

const PCRDataContext = createContext<PCRDataContextProps>(
  null as unknown as PCRDataContextProps,
)

export default PCRDataContext
