import { formatNumberColumns } from '@ors/components/manage/Blocks/ProjectsListing/utils'
import { defaultColDef } from '../PCRListing/schema'
import {
  titleColumnDef,
  SelectableTitleCell,
  dateCompletedColumnDef,
} from './schemaHelpers'
import { pcrFieldsMapping } from '../constants'

import { ValueGetterParams, ITooltipParams } from 'ag-grid-community'

const getColumnDefsProjects = (
  selectedProjectIds: number[],
  setSelectedProjectIds: (ids: number[]) => void,
) => ({
  columnDefs: [
    {
      ...titleColumnDef,
      cellRenderer: SelectableTitleCell,
      cellRendererParams: { selectedProjectIds, setSelectedProjectIds },
    },
    {
      headerName: pcrFieldsMapping.status,
      field: 'status',
      tooltipField: 'status',
    },
    {
      headerName: pcrFieldsMapping.cluster,
      field: 'cluster',
      tooltipField: 'cluster',
      minWidth: 150,
    },
    dateCompletedColumnDef,
    {
      headerName: pcrFieldsMapping.total_funding,
      valueGetter: (params: ValueGetterParams) =>
        '$' + formatNumberColumns(params, 'total_funding'),
      tooltipValueGetter: (params: ITooltipParams) =>
        '$' +
        formatNumberColumns(params, 'total_funding', {
          minimumFractionDigits: 2,
          maximumFractionDigits: 10,
        }),
    },
  ],
  defaultColDef,
})

export default getColumnDefsProjects
