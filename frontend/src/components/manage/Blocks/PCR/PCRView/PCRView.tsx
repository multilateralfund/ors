import { useContext, useState } from 'react'

import { NavigationButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import PCRBulkExtractionModal from '../PCRListing/PCRBulkExtractionModal'
import PCRGenderMainstreaming from './PCRViewTabs/PCRGenderMainstreaming'
import PCRResultsAssessment from './PCRViewTabs/PCRResultsAssessment'
import PCRSummaryOfKeyData from './PCRViewTabs/PCRSummaryOfKeyData'
import PCRLessonsLearned from './PCRViewTabs/PCRLessonsLearned'
import PCRCausesOfDelay from './PCRViewTabs/PCRCausesOfDelay'
import PCRDocumentation from './PCRViewTabs/PCRDocumentation'
import PCROverview from './PCRViewTabs/PCROverview'
import PCRHistory from './PCRViewTabs/PCRHistory'
import PCRSdgs from './PCRViewTabs/PCRSdgs'

import { IoDownloadOutline } from 'react-icons/io5'
import { Tabs, Tab } from '@mui/material'

const PCRView = () => {
  const { pcr } = useContext(PCRDataContext)

  const [currentTab, setCurrentTab] = useState<number>(0)
  const [isDownloadOpen, setIsDownloadOpen] = useState(false)

  const tabs = [
    {
      id: 'overview',
      label: 'Overview',
      component: <PCROverview />,
    },
    {
      id: 'summary_of_key_data',
      label: 'Summary of key data',
      component: <PCRSummaryOfKeyData />,
    },
    {
      id: 'results_assessment',
      label: 'Project results',
      component: <PCRResultsAssessment />,
    },
    {
      id: 'causes_of_delay',
      label: 'Causes of delay',
      component: <PCRCausesOfDelay />,
    },
    {
      id: 'lessons_learned',
      label: 'Lessons learned',
      component: <PCRLessonsLearned />,
    },
    {
      id: 'gender_mainstreaming',
      label: 'Gender mainstreaming',
      component: <PCRGenderMainstreaming />,
    },
    {
      id: 'sdgs_contribution',
      label: 'SDGs',
      component: <PCRSdgs />,
    },
    {
      id: 'supporting_evidences',
      label: 'Other supporting evidence',
      component: <PCRDocumentation />,
    },
    ...(!pcr.data?.latest_pcr_id
      ? [
          {
            id: 'history',
            label: 'History',
            component: <PCRHistory />,
          },
        ]
      : []),
  ]

  const nextTab = tabs[currentTab + 1]

  return (
    <>
      <div className="flex items-center justify-between gap-4">
        <Tabs
          aria-label="pcr-view"
          className="sectionsTabs pcrTabs min-w-0 flex-1"
          variant="scrollable"
          scrollButtons="auto"
          allowScrollButtonsMobile
          TabIndicatorProps={{
            className: 'h-0',
            style: { transitionDuration: '150ms' },
          }}
          value={currentTab}
          onChange={(_, newValue) => {
            setCurrentTab(newValue)
          }}
        >
          {tabs.map(({ id, label }) => (
            <Tab key={id} aria-controls={id} {...{ id, label }} />
          ))}
        </Tabs>
        {!pcr.data?.latest_pcr_id && (
          <div
            className="flex shrink-0 cursor-pointer items-center gap-x-2 text-nowrap"
            onClick={() => setIsDownloadOpen(true)}
          >
            <span>Download PCR</span>
            <IoDownloadOutline className="mb-0.5 text-xl text-secondary" />
          </div>
        )}
      </div>
      <div className="rounded-b-lg rounded-r-lg border border-solid border-primary p-6">
        {tabs[currentTab].component}
        {nextTab && (
          <div className="mt-5 flex justify-end">
            <NavigationButton
              className="!h-10 !border-primary !bg-primary !text-mlfs-hlYellow"
              extraText={nextTab.label}
              setCurrentTab={setCurrentTab}
            />
          </div>
        )}
      </div>
      {isDownloadOpen && pcr.data && (
        <PCRBulkExtractionModal
          open={isDownloadOpen}
          onClose={() => setIsDownloadOpen(false)}
          params={{ meta_project_id: pcr.data.meta_project_id }}
          title="Download PCR"
        />
      )}
    </>
  )
}

export default PCRView
