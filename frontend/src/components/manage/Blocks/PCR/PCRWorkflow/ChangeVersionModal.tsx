import { useContext, useState } from 'react'

import CustomLink from '@ors/components/ui/Link/Link'
import { CancelButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import LastTrancheIndicatorsModal from '../PCRCreate/LastTrancheIndicatorsModal'
import { PCRLastTrancheType } from '../interfaces'
import { api } from '@ors/helpers'

import { Modal, Box, Typography, CircularProgress } from '@mui/material'
import { capitalize, isEmpty, omit } from 'lodash'
import { useLocation, useParams } from 'wouter'
import { enqueueSnackbar } from 'notistack'

const ChangeVersionModal = ({
  modalType,
  setModalType,
  editPCR,
}: {
  modalType: string | null
  setModalType: (modalType: string | null) => void
  editPCR?: (showSuccess?: boolean) => Promise<boolean>
}) => {
  const { pcr_id, project_id } = useParams<Record<string, string>>()
  const { pcr, pcrVersions } = useContext(PCRDataContext)
  const [_, setLocation] = useLocation()

  const [isProcessing, setIsProcessing] = useState(false)
  const [lastTrancheError, setLastTrancheError] = useState<{
    title: string
    message: string
    projects: PCRLastTrancheType[]
    canFixInEdit: boolean
  } | null>(null)

  const actions: Record<
    string,
    {
      title: string
      endpoint: string
      successMessage: string
      confirmMessage?: string
      label?: string
    }
  > = {
    submit: {
      title: 'submit',
      endpoint: 'submit',
      successMessage: 'PCR submitted successfully.',
      confirmMessage:
        'Are you sure you want to submit this PCR to the MLF Secretariat?',
      label: 'Submit to Secretariat',
    },
    'send back': {
      title: 'send back',
      endpoint: 'send_back_for_revision',
      successMessage: 'PCR sent back for revision successfully.',
      confirmMessage:
        pcr.data?.status === 'Endorsed'
          ? 'Are you sure you want to unlock this endorsed PCR and send it back to the lead agency for revision?'
          : 'Are you sure you want to send this PCR back to the lead agency for revision?',
      label: 'Send back for revision',
    },
    endorse: {
      title: 'endorse',
      endpoint: 'endorse',
      successMessage: 'PCR endorsed successfully.',
    },
  }

  const action = modalType ? actions[modalType] : null
  const modalTitle = action?.title ?? ''
  const actionLabel = action?.label ?? `${capitalize(modalTitle)} PCR`

  const changePCRStatus = async () => {
    if (!action) {
      return
    }

    try {
      await api(
        `api/project-completion-reports/${pcr_id}/${action.endpoint}/`,
        { method: 'POST' },
      )

      pcr.refetch()
      pcrVersions.refetch()
      setLocation(`/pcr/${project_id}/${pcr_id}`)
      enqueueSnackbar(<>{action.successMessage}</>, { variant: 'success' })
    } catch (error) {
      const data =
        error instanceof Response ? await error.json().catch(() => null) : null

      const lastTrancheProjects = data?.errors?.last_tranche_projects
      const errorMessage =
        data?.error ?? `Could not ${modalTitle} PCR. Please try again.`

      const canFixInEdit =
        !editPCR &&
        (!isEmpty(omit(data?.errors, 'last_tranche_projects')) ||
          !!data?.not_approved_projects) &&
        !!pcr.data?.editable

      if (lastTrancheProjects?.length) {
        setLastTrancheError({
          title: actionLabel,
          message: errorMessage,
          projects: lastTrancheProjects,
          canFixInEdit,
        })
        return
      }

      enqueueSnackbar(<>{errorMessage}</>, { variant: 'error' })

      if (canFixInEdit) {
        setLocation(`/pcr/${project_id}/${pcr_id}/edit`)
      }
    }
  }

  const closeLastTrancheError = () => {
    if (lastTrancheError?.canFixInEdit) {
      setLocation(`/pcr/${project_id}/${pcr_id}/edit`)
    }

    setLastTrancheError(null)
  }

  const onAction = async () => {
    setIsProcessing(true)

    const isSaved = editPCR ? await editPCR(false) : true

    if (isSaved) {
      await changePCRStatus()
    }

    setIsProcessing(false)
    setModalType(null)
  }

  const onClose = () => {
    if (!isProcessing) {
      setModalType(null)
    }
  }

  return (
    <>
      {lastTrancheError && (
        <LastTrancheIndicatorsModal
          title={lastTrancheError.title}
          message={lastTrancheError.message}
          projects={lastTrancheError.projects}
          onClose={closeLastTrancheError}
        />
      )}
      <Modal
        aria-labelledby="change-version-modal"
        open={!!modalType}
        onClose={onClose}
      >
        <Box className="flex w-full max-w-[90%] flex-col px-0 absolute-center md:max-w-2xl">
          <Typography className="mx-6 mb-4 mt-1 text-2xl font-medium">
            {actionLabel}
          </Typography>
          <div className="mb-4 bg-common-containerBg p-6 text-lg">
            {action?.confirmMessage ??
              `Are you sure you want to ${modalTitle} this PCR?`}
          </div>
          <div className="mr-6 flex flex-wrap justify-end gap-3">
            <CustomLink
              className="h-10 px-4 py-2 text-lg uppercase"
              onClick={onAction}
              disabled={isProcessing}
              href={null}
              variant="contained"
              color="secondary"
              button
            >
              {actionLabel}
            </CustomLink>
            <CancelButton onClick={onClose} />
            {isProcessing && (
              <CircularProgress
                className="mb-1 ml-1.5 mt-auto"
                color="inherit"
                size="30px"
              />
            )}
          </div>
        </Box>
      </Modal>
    </>
  )
}

export default ChangeVersionModal
