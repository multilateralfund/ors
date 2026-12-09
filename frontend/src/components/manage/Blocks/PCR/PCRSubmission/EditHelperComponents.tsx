import { ReactNode } from 'react'

import { SubmitButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'

import { Button, Radio } from '@mui/material'
import { IoTrash } from 'react-icons/io5'
import cx from 'classnames'

export const AddEntityButton = ({
  title,
  action,
  nrEntities,
}: {
  title: string
  action: () => void
  nrEntities: number
}) => (
  <SubmitButton
    title={`+ ${title}`}
    onSubmit={action}
    className={cx(
      'mr-auto min-h-8 !border-primary !bg-primary !font-normal !text-mlfs-hlYellow',
      { 'mt-4': nrEntities > 0 },
    )}
  />
)

export const DeleteEntityButton = ({
  title,
  onAction,
}: {
  title: string
  onAction: () => void
}) => (
  <Button
    size="small"
    variant="outlined"
    startIcon={<IoTrash size={14} className="mb-0.5" />}
    className="h-8 items-center rounded border-[#e5e7eb] bg-white px-3 py-1 normal-case text-[#8a2323]"
    onClick={onAction}
  >
    {title}
  </Button>
)

export const SubmissionStatus = (status: string) => (
  <div className="mt-4 flex items-center gap-3">
    <span>Submission status:</span>
    <span className="rounded border border-solid border-[#002A3C] px-1 py-0.5 font-medium uppercase leading-tight text-[#002A3C]">
      {status}
    </span>
  </div>
)

const SelectedRadioIcon = () => (
  <svg width="18" height="18" viewBox="0 0 18 18">
    <circle cx="9" cy="9" r="8" fill="#DFFF00" />
    <circle cx="9" cy="9" r="3" fill="#092D3A" />
  </svg>
)

const UnselectedRadioIcon = () => (
  <svg width="18" height="18" viewBox="0 0 18 18">
    <circle
      cx="9"
      cy="9"
      r="7.5"
      fill="white"
      stroke="#94A3B8"
      strokeWidth="1.2"
    />
  </svg>
)

const SectionApplyingOption = ({
  label,
  checked,
  onClick,
}: {
  label: string
  checked: boolean
  onClick: () => void
}) => (
  <Button
    className={cx(
      'mt-1 gap-1.5 !rounded-full border border-solid px-3 py-0.5 text-[16px] !normal-case',
      checked
        ? 'border-primary bg-primary text-white hover:!bg-primary hover:!text-white'
        : 'border-gray-200 bg-white text-primary hover:!bg-white hover:!text-primary',
    )}
    onClick={onClick}
  >
    <Radio
      checked={checked}
      checkedIcon={<SelectedRadioIcon />}
      icon={<UnselectedRadioIcon />}
      sx={{ p: 0 }}
    />
    {label}
  </Button>
)

export const SectionApplyingSelection = ({
  value,
  onChange,
  info,
}: {
  value: boolean
  onChange: (value: boolean) => void
  info?: ReactNode
}) => (
  <>
    <SectionApplyingOption
      label="Yes"
      checked={value}
      onClick={() => onChange(true)}
    />
    {info}
    <SectionApplyingOption
      label="No"
      checked={!value}
      onClick={() => onChange(false)}
    />
  </>
)
