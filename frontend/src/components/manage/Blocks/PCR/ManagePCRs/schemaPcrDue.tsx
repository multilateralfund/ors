import { titleColumnDef, dateCompletedColumnDef } from './schemaHelpers'
import { defaultColDef } from '../PCRListing/schema'
import PcrDueDateCell from './PcrDueDateCell'
import { pcrFieldsMapping } from '../constants'
import { formatDate } from '../utils'

import { ValueGetterParams, ITooltipParams } from 'ag-grid-community'

const getColumnDefsPcrDue = (
  unmarkProjects: (ids: number[]) => void,
  updatePcrDueDate: (id: number, date: string) => void,
) => ({
  columnDefs: [
    titleColumnDef,
    dateCompletedColumnDef,
    {
      headerName: pcrFieldsMapping.pcr_due,
      minWidth: 220,
      suppressKeyboardEvent: () => true,
      valueGetter: (params: ValueGetterParams) =>
        formatDate(params.data.pcr_due_date),
      tooltipValueGetter: ({ value }: ITooltipParams) => value,
      cellRenderer: PcrDueDateCell,
      cellRendererParams: { unmarkProjects, updatePcrDueDate },
    },
  ],
  defaultColDef,
})

export default getColumnDefsPcrDue
