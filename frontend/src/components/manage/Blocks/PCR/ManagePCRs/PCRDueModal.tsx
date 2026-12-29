import { useState } from 'react'

import CustomLink from '@ors/components/ui/Link/Link'
import { TypeableDateInput } from '@ors/components/manage/Blocks/Replenishment/Inputs'
import { Label } from '@ors/components/manage/Blocks/BusinessPlans/BPUpload/helpers'
import {
  CancelButton,
  FieldErrorIndicator,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { requiredMessage } from '../constants'
import { actionText } from './manageConstants'

import { CircularProgress, Modal, Typography, Box } from '@mui/material'
import { upperFirst } from 'lodash'

const PCRDueModal = ({
  action,
  isLoading,
  onConfirm,
  onClose,
}: {
  action: keyof typeof actionText
  isLoading: boolean
  onConfirm: (pcrDueDate: string) => void
  onClose: () => void
}) => {
  const [pcrDueDate, setPcrDueDate] = useState('')

  const isMarking = action === 'mark'
  const actionLabel = actionText[action]

  const handleClose = () => {
    if (!isLoading) {
      onClose()
    }
  }

  return (
    <Modal open aria-labelledby="pcr-due-modal" onClose={handleClose}>
      <Box className="flex w-full max-w-[90%] flex-col gap-3 absolute-center md:max-w-xl">
        <Typography id="pcr-due-modal" className="text-2xl font-medium">
          {upperFirst(actionLabel)}
        </Typography>
        <Typography className="text-lg">
          {isMarking
            ? 'Are you sure you want to mark the selected project(s) as PCR due?'
            : 'Are you sure you want to remove the PCR due status from the selected project?'}
        </Typography>
        {isMarking && (
          <div className="my-4 flex flex-wrap items-center gap-2">
            <Label>PCR due date</Label>
            <div className="flex items-center">
              <TypeableDateInput
                id="pcr_due_date"
                className="!ml-0 h-10 w-40 !flex-grow-0"
                value={pcrDueDate}
                onChange={(event) => setPcrDueDate(event.target.value)}
              />
              {!pcrDueDate && (
                <FieldErrorIndicator
                  field="pcr_due_date"
                  errors={{ pcr_due_date: [requiredMessage] }}
                />
              )}
            </div>
          </div>
        )}
        <div className="flex flex-wrap items-center justify-end gap-3">
          <CustomLink
            className="h-10 text-lg"
            href={null}
            disabled={isLoading || (isMarking && !pcrDueDate)}
            onClick={() => onConfirm(pcrDueDate)}
            variant="contained"
            color="secondary"
            button
          >
            {actionLabel}
          </CustomLink>
          <CancelButton onClick={handleClose} />
          {isLoading && (
            <CircularProgress className="ml-1.5" color="inherit" size="30px" />
          )}
        </div>
      </Box>
    </Modal>
  )
}

export default PCRDueModal
