import { useContext, useState } from 'react'

import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'

import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
} from '@mui/material'

const PCRRecoveryDialog = () => {
  const { loadRecoveryData, restoreRecoveryData, clearRecoveryData } =
    useContext(PCRDataContext)

  const [recoveryData] = useState(loadRecoveryData)
  const [isOpen, setIsOpen] = useState(!!recoveryData)

  const discardRecoveryData = () => {
    clearRecoveryData()
    setIsOpen(false)
  }

  const loadRecovery = () => {
    if (recoveryData) {
      restoreRecoveryData(recoveryData)
    }
    setIsOpen(false)
  }

  return (
    <Dialog
      aria-describedby="pcr-recovery-description"
      aria-labelledby="pcr-recovery-title"
      open={isOpen}
    >
      <DialogTitle id="pcr-recovery-title">Recovery data available</DialogTitle>
      <DialogContent>
        <DialogContentText
          id="pcr-recovery-description"
          className="text-pretty"
        >
          Unsaved data exists for the current PCR, would you like to recover it?
        </DialogContentText>
      </DialogContent>
      <DialogActions>
        <Button onClick={discardRecoveryData}>Discard recovery data</Button>
        <Button onClick={loadRecovery}>Load recovery data</Button>
      </DialogActions>
    </Dialog>
  )
}

export default PCRRecoveryDialog
