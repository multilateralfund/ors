import { useState } from 'react'

import CustomLink from '@ors/components/ui/Link/Link'
import { CancelButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { pcrExportSections, pcrExportFormats } from './listingConstants'
import { PCRExportType } from '../interfaces'
import { api } from '@ors/helpers'

import { useLocation, useParams } from 'wouter'
import { enqueueSnackbar } from 'notistack'
import { find, map, omit } from 'lodash'
import cx from 'classnames'
import {
  Box,
  Checkbox,
  CircularProgress,
  FormControlLabel,
  Modal,
  Radio,
  RadioGroup,
  Typography,
} from '@mui/material'

const sectionIds = map(pcrExportSections, 'id')

const PCRExportModal = ({
  title,
  params,
  totalCount = 0,
  onClose,
}: {
  title: string
  params: Record<string, any>
  totalCount?: number
  onClose: () => void
}) => {
  const [_, setLocation] = useLocation()
  const { project_id, pcr_id } = useParams<Record<string, string>>()

  const [selectedSections, setSelectedSections] = useState<string[]>(sectionIds)
  const [outputFormat, setOutputFormat] = useState(pcrExportFormats[0].id)
  const [isLoading, setIsLoading] = useState(false)

  const areAllSectionsSelected = selectedSections.length === sectionIds.length

  const changeSelectedSections = (sectionId: string) => {
    setSelectedSections((prev) =>
      prev.includes(sectionId)
        ? prev.filter((id) => id !== sectionId)
        : [...prev, sectionId],
    )
  }

  const exportPcrs = async () => {
    setIsLoading(true)

    try {
      const pcrExport = await api<PCRExportType>(
        'api/pcr-metaprojects/export_pcrs/',
        {
          data: { output_format: outputFormat, sections: selectedSections },
          params: omit(params, ['limit', 'offset']),
          method: 'POST',
        },
      )

      if (!pcrExport) {
        throw new Error('Empty export response')
      }

      setLocation(
        pcr_id
          ? `/pcr/exports/${pcrExport.id}/${project_id}/${pcr_id}`
          : `/pcr/exports/${pcrExport.id}`,
      )
    } catch (error) {
      const data =
        error instanceof Response ? await error.json().catch(() => null) : null

      enqueueSnackbar(
        data?.detail ?? 'The export could not be started. Please try again.',
        { variant: 'error' },
      )
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    if (!isLoading) {
      onClose()
    }
  }

  return (
    <Modal open aria-labelledby="pcr-export-modal" onClose={handleClose}>
      <Box className="flex max-h-[90vh] w-full max-w-[90%] flex-col overflow-y-auto px-0 absolute-center md:max-w-2xl">
        <Typography
          id="pcr-export-modal"
          className={cx(
            'mx-6 mt-1 text-2xl font-medium',
            pcr_id ? 'mb-4' : 'mb-1',
          )}
        >
          {title}
        </Typography>
        {!pcr_id && (
          <Typography className="mx-6 mb-4 text-lg text-[#4D4D4D]">
            {totalCount} PCR{totalCount === 1 ? '' : 's'} matching the filters
            applied in the listing.
          </Typography>
        )}
        <div className="mb-4 flex flex-col gap-4 bg-common-containerBg p-6 text-lg">
          <div className="flex flex-col">
            <Typography className="mb-1 text-lg font-medium">
              Sections
            </Typography>
            <FormControlLabel
              label="Select all"
              className="w-fit"
              control={
                <Checkbox
                  checked={areAllSectionsSelected}
                  indeterminate={
                    selectedSections.length > 0 && !areAllSectionsSelected
                  }
                  onChange={() =>
                    setSelectedSections(
                      areAllSectionsSelected ? [] : sectionIds,
                    )
                  }
                  sx={{ color: 'black' }}
                  size="small"
                />
              }
            />
            <div className="ml-6 grid grid-cols-1 sm:grid-cols-2">
              {map(pcrExportSections, ({ id, label }) => (
                <FormControlLabel
                  key={id}
                  label={label}
                  className="w-fit"
                  control={
                    <Checkbox
                      checked={selectedSections.includes(id)}
                      onChange={() => changeSelectedSections(id)}
                      sx={{ color: 'black' }}
                      size="small"
                    />
                  }
                />
              ))}
            </div>
          </div>
          <div className="flex flex-col">
            <Typography className="mb-1 text-lg font-medium">Format</Typography>
            <RadioGroup
              row
              aria-label="Export format"
              value={outputFormat}
              onChange={(event) => setOutputFormat(event.target.value)}
            >
              {map(pcrExportFormats, ({ id, label }) => (
                <FormControlLabel
                  key={id}
                  value={id}
                  label={label}
                  control={<Radio sx={{ color: 'black' }} size="small" />}
                />
              ))}
            </RadioGroup>
            <Typography className="text-base text-[#4D4D4D]">
              {find(pcrExportFormats, { id: outputFormat })?.description}
            </Typography>
          </div>
        </div>
        <div className="mr-6 flex flex-wrap items-center justify-end gap-3">
          <CustomLink
            className="h-10 text-lg uppercase"
            href={null}
            disabled={isLoading || selectedSections.length === 0}
            onClick={exportPcrs}
            variant="contained"
            color="secondary"
            button
          >
            Extract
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

export default PCRExportModal
