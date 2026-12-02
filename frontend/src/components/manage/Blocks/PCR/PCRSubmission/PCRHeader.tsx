import { useContext, useState } from 'react'

import CancelWarningModal from '@ors/components/manage/Blocks/ProjectsListing/ProjectSubmission/CancelWarningModal'
import HeaderTitle from '@ors/components/theme/Header/HeaderTitle'
import { RedirectBackButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { PageHeading } from '@ors/components/ui/Heading/Heading'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import { VersionsList } from '../PCRView/PCRViewTabs/ViewHelperComponents'
import PCRCreateActionButtons from '../PCRCreate/PCRCreateActionButtons'
import PCREditActionButtons from '../PCREdit/PCREditActionButtons'
import { SubmissionStatus } from './EditHelperComponents'

import { CircularProgress } from '@mui/material'
import { useLocation } from 'wouter'

const PCRHeader = ({ mode }: { mode: string }) => {
  const [_, setLocation] = useLocation()

  const { pcr, pcrMetaproject, updatedSections } = useContext(PCRDataContext)

  const [isLoading, setIsLoading] = useState<boolean>(false)
  const [isCancelModalOpen, setIsCancelModalOpen] = useState(false)
  const [redirectUrl, setRedirectUrl] = useState<string>()
  const [showVersionsMenu, setShowVersionsMenu] = useState(false)

  const onCancel = () => {
    if (updatedSections.size > 0) {
      setRedirectUrl(undefined)
      setIsCancelModalOpen(true)
    } else {
      setLocation('/projects-listing/listing')
    }
  }

  const onSelectVersion = (href: string) => {
    setShowVersionsMenu(false)

    if (updatedSections.size > 0) {
      setRedirectUrl(href)
      setIsCancelModalOpen(true)
    } else {
      setLocation(href)
    }
  }

  return (
    <HeaderTitle>
      <div className="align-center flex flex-wrap justify-between gap-4">
        <div className="flex flex-col">
          <div className="flex flex-row flex-wrap gap-2">
            <RedirectBackButton withRedirect={false} onAction={onCancel} />
            <div className="mb-3 flex gap-2 text-lg uppercase tracking-[0.05em] text-[#4D4D4D]">
              <span>/</span>
              <span>{mode === 'edit' ? 'Edit' : 'Create'} PCR</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 sm:flex-nowrap">
            <PageHeading className="min-w-0 [overflow-wrap:anywhere]">
              {mode === 'edit' ? (
                <>
                  <span className="font-medium text-[#4D4D4D]">Edit PCR: </span>
                  <span>{pcrMetaproject?.data?.umbrella_code}</span>
                </>
              ) : (
                'New PCR submission'
              )}
            </PageHeading>
            <VersionsList
              {...{ showVersionsMenu, setShowVersionsMenu, onSelectVersion }}
            />
          </div>
        </div>
        {isCancelModalOpen && (
          <CancelWarningModal
            mode={`PCR ${mode === 'edit' ? 'updating' : 'creation'}`}
            url={redirectUrl}
            isModalOpen={isCancelModalOpen}
            setIsModalOpen={setIsCancelModalOpen}
          />
        )}
        <div className="ml-auto mt-auto flex items-center gap-2.5">
          {mode === 'add' ? (
            <PCRCreateActionButtons {...{ setIsLoading }} />
          ) : (
            <PCREditActionButtons {...{ setIsLoading }} />
          )}
          {isLoading && (
            <CircularProgress color="inherit" size="30px" className="ml-1.5" />
          )}
        </div>
      </div>
      {mode === 'edit' && !!pcr.data && SubmissionStatus(pcr.data.status)}
    </HeaderTitle>
  )
}

export default PCRHeader
