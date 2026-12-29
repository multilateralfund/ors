import { PropsWithChildren } from 'react'

import { pcrFieldsMapping } from '../constants'
import { formatDate } from '../utils'

import { Checkbox, Chip, Tooltip } from '@mui/material'
import {
  ValueGetterParams,
  ICellRendererParams,
  ITooltipParams,
} from 'ag-grid-community'

export const TitleCell = ({
  value,
  data,
  children,
}: PropsWithChildren<ICellRendererParams>) => (
  <div className="relative flex items-center px-16 py-1 text-center">
    {children}
    <div className="flex min-w-0 flex-1 flex-col">
      <span className="truncate text-sm font-medium">{value ?? 'N/A'}</span>
      {data.type === 'Individual' && (
        <span className="line-clamp-3 whitespace-normal break-words text-sm font-medium">
          {data.projects[0].title}
        </span>
      )}
      <span className="truncate text-xs text-gray-600">
        {data.country ?? 'N/A'} · {data.lead_agency ?? '[agency]'}
      </span>
    </div>
    {data.ad_hoc_pcr && (
      <Tooltip title="Ad-hoc PCR" placement="top">
        <Chip
          label="Ad-hoc"
          className="absolute right-2 border-sky-300 bg-sky-50 text-sky-700"
          variant="outlined"
          size="small"
        />
      </Tooltip>
    )}
  </div>
)

export const SelectableTitleCell = ({
  selectedProjectIds,
  setSelectedProjectIds,
  ...props
}: ICellRendererParams & {
  selectedProjectIds: number[]
  setSelectedProjectIds: (ids: number[]) => void
}) => (
  <TitleCell {...props}>
    <Checkbox
      className="absolute left-2"
      checked={selectedProjectIds.includes(props.data.id)}
      onChange={(event) => {
        const metaprojectId = props.data.id

        setSelectedProjectIds(
          event.target.checked
            ? [...selectedProjectIds, metaprojectId]
            : selectedProjectIds.filter((id) => id !== metaprojectId),
        )
      }}
      sx={{ color: 'black' }}
    />
  </TitleCell>
)

const TooltipTitleCell = ({ value, data }: ITooltipParams) =>
  `${value ?? 'N/A'}${
    data.type === 'Individual' ? ` · ${data.projects[0].title}` : ''
  } · ${data.country ?? 'N/A'} · ${data.lead_agency ?? '[agency]'}`

export const titleColumnDef = {
  headerName: 'Metacode / Title / Country / Agency',
  field: 'umbrella_code',
  autoHeight: true,
  minWidth: 300,
  cellClass: '!pl-0',
  cellRenderer: TitleCell,
  tooltipValueGetter: TooltipTitleCell,
}

export const dateCompletedColumnDef = {
  headerName: pcrFieldsMapping.date_of_completion,
  valueGetter: (params: ValueGetterParams) =>
    formatDate(params.data.date_of_completion),
  tooltipValueGetter: ({ value }: ITooltipParams) => value,
}
