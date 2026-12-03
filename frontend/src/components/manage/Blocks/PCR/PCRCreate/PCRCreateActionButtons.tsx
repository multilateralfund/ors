import { useContext, useState } from 'react'

import CancelWarningModal from '@ors/components/manage/Blocks/ProjectsListing/ProjectSubmission/CancelWarningModal'
import { SubmitButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { CancelLinkButton } from '@ors/components/ui/Button/Button'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import LastTrancheIndicatorsModal from './LastTrancheIndicatorsModal'
import { PCRActionButtons, PCRLastTrancheErrorType } from '../interfaces'
import { getFormData, getLastTrancheError } from '../utils'
import { formatApiUrl } from '@ors/helpers'

import { enqueueSnackbar } from 'notistack'
import { useLocation } from 'wouter'
import Cookies from 'js-cookie'

const PCRCreateActionButtons = ({ setIsLoading }: PCRActionButtons) => {
  const [_, setLocation] = useLocation()
  const {
    PCRData,
    setErrors,
    pcrMetaproject,
    pcrDefaultData,
    ratingOptions,
    updatedSections,
    clearUpdatedSections,
    clearRecoveryData,
  } = useContext(PCRDataContext)
  const metaProjectId = pcrMetaproject.data?.id

  const [isCancelModalOpen, setIsCancelModalOpen] = useState(false)
  const [lastTrancheError, setLastTrancheError] =
    useState<PCRLastTrancheErrorType | null>(null)

  const isSaveDisabled = !metaProjectId

  const createPCR = async () => {
    setIsLoading(true)

    try {
      if (!metaProjectId) {
        throw new Error('PCR metaproject data is not loaded.')
      }

      const formData = getFormData(
        pcrDefaultData,
        PCRData,
        metaProjectId,
        ratingOptions,
      )

      const csrftoken = Cookies.get('csrftoken')

      const response = await fetch(
        formatApiUrl('api/project-completion-reports/'),
        {
          body: formData,
          headers: { ...(csrftoken ? { 'X-CSRFToken': csrftoken } : {}) },
          credentials: 'include',
          method: 'POST',
        },
      )
      const data = await response.json().catch(() => null)

      if (!response.ok) {
        const lastTrancheError = getLastTrancheError(data)

        if (lastTrancheError) {
          setLastTrancheError(lastTrancheError)
          return
        }

        setErrors(data)

        throw data ?? { message: 'An error occurred' }
      }

      enqueueSnackbar(<>PCR created successfully.</>, {
        variant: 'success',
      })
      clearUpdatedSections()
      clearRecoveryData()
      setLocation(`/pcr/${metaProjectId}/${data.id}/edit`)
    } catch (error) {
      enqueueSnackbar(<>An error occurred. Please try again.</>, {
        variant: 'error',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const onCancel = () => {
    if (updatedSections.size > 0) {
      setIsCancelModalOpen(true)
    } else {
      setLocation('/pcr')
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-end gap-2.5">
      <CancelLinkButton title="Cancel" href={null} onClick={onCancel} />
      <SubmitButton
        title="Create PCR (draft)"
        onSubmit={createPCR}
        isDisabled={isSaveDisabled}
        className="!py-2"
      />
      {lastTrancheError && (
        <LastTrancheIndicatorsModal
          lastTrancheError={lastTrancheError}
          onClose={() => setLastTrancheError(null)}
        />
      )}
      {isCancelModalOpen && (
        <CancelWarningModal
          mode="PCR creation"
          url="/pcr"
          isModalOpen={isCancelModalOpen}
          setIsModalOpen={setIsCancelModalOpen}
        />
      )}
    </div>
  )
}

export default PCRCreateActionButtons
