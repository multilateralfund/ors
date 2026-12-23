import Link from '@ors/components/ui/Link/Link'
import { formatDate } from '@ors/components/manage/Blocks/AnnualProgressReport/utils'
import { LegacyPCRIcon } from '../PCRArchive/PCRArchiveTabs/ArchiveHelperComponents'
import { PCRListingViewType, PCRSelectedRowType } from './listingInterfaces'
import { pcrStatusColors } from './listingConstants'
import { pcrFieldsMapping } from '../constants'

import { MdExpandLess, MdExpandMore } from 'react-icons/md'
import { Checkbox, Chip, Tooltip } from '@mui/material'
import { IoEllipse } from 'react-icons/io5'
import { map } from 'lodash'
import {
  ValueGetterParams,
  ICellRendererParams,
  ITooltipParams,
} from 'ag-grid-community'

export const defaultColDef = {
  headerClass: 'ag-text-center',
  cellClass: 'ag-text-center ag-cell-ellipsed',
  minWidth: 120,
  resizable: true,
  sortable: false,
}

const getTitleValue = ({ data }: ValueGetterParams) =>
  data.isMetaproject && data.type === 'Individual' && data.umbrella_code
    ? `[${data.umbrella_code}] ${data.title ?? ''}`
    : data.title

const getPcrHref = ({
  metaprojectId,
  pcr_id,
  legacy_pcr_id,
  legacy_individual_pcr_id,
}: ICellRendererParams['data']) => {
  if (pcr_id) return `/pcr/${metaprojectId}/${pcr_id}`
  if (legacy_pcr_id) return `/pcr/${metaprojectId}/archive/${legacy_pcr_id}`
  if (legacy_individual_pcr_id)
    return `/pcr/${metaprojectId}/archive-individual/${legacy_individual_pcr_id}`

  return null
}

const toggleMetaproject = ({ data, node, api }: ICellRendererParams) => {
  const shouldExpand = !data.isExpanded

  const projects = map(data.projects, (project) => ({
    ...project,
    isMetaproject: false,
  }))

  node.setData({ ...data, isExpanded: shouldExpand })
  api.applyTransaction(
    shouldExpand
      ? { add: projects, addIndex: (node.rowIndex ?? 0) + 1 }
      : { remove: projects },
  )
  api.refreshCells({ rowNodes: [node], suppressFlash: true, force: true })
}

const getColumnDefs = (
  view: PCRListingViewType,
  canEditPCR: boolean,
  selectedRow: PCRSelectedRowType | null,
  setSelectedRow: (row: PCRSelectedRowType | null) => void,
) => ({
  columnDefs: [
    {
      headerName: `${pcrFieldsMapping.metacode} / ${pcrFieldsMapping.title}`,
      cellClass: '!pl-0',
      minWidth: 300,
      valueGetter: getTitleValue,
      tooltipValueGetter: (params: ITooltipParams) => params.value,
      cellRenderer: (props: ICellRendererParams) => {
        const { metaprojectId, pcr_id, isMetaproject, pcr_editable } =
          props.data

        const pcrHref = isMetaproject ? getPcrHref(props.data) : null
        const isSelectable = view === 'projects' ? canEditPCR : pcr_editable

        return (
          <div className="flex items-center gap-1 p-2">
            {isMetaproject ? (
              <div className="flex w-14 shrink-0 items-center">
                {props.data.type === 'Multi-year agreement' ? (
                  <div
                    className="h-4 w-4 shrink-0 cursor-pointer"
                    onClick={() => toggleMetaproject(props)}
                  >
                    {props.data.isExpanded ? (
                      <MdExpandLess size={16} />
                    ) : (
                      <MdExpandMore size={16} />
                    )}
                  </div>
                ) : (
                  <div className="w-4 shrink-0" />
                )}
                {isSelectable && (
                  <Checkbox
                    checked={selectedRow?.metaprojectId === metaprojectId}
                    onChange={(event) =>
                      setSelectedRow(
                        event.target.checked
                          ? {
                              metaprojectId,
                              pcrId: pcr_id ?? null,
                              editable: !!pcr_editable,
                            }
                          : null,
                      )
                    }
                    sx={{ color: 'black' }}
                  />
                )}
              </div>
            ) : (
              <div className="w-14 shrink-0" />
            )}
            <span className="min-w-0 flex-1 truncate text-center">
              {pcrHref ? (
                <Link className="text-sm text-inherit" href={pcrHref}>
                  {props.value}
                </Link>
              ) : (
                props.value
              )}
            </span>
            <div className="flex min-w-14 shrink-0 items-center justify-end gap-1">
              {isMetaproject && view === 'projects' && (
                <>
                  {props.data.ad_hoc_pcr && (
                    <Tooltip title="Ad-hoc PCR" placement="top" arrow>
                      <Chip
                        label="Ad-hoc"
                        className="border-sky-300 bg-sky-50 text-sky-700"
                        variant="outlined"
                        size="small"
                      />
                    </Tooltip>
                  )}
                  {props.data.pcr_due && (
                    <Tooltip title="PCR due" placement="top" arrow>
                      <Chip
                        label="Due"
                        className="border-rose-300 bg-rose-50 text-rose-800"
                        variant="outlined"
                        size="small"
                      />
                    </Tooltip>
                  )}
                </>
              )}
              {isMetaproject && view === 'completed' && (
                <>
                  {props.data.pcr_approved_in_latest_meeting && (
                    <Tooltip
                      title="PCR endorsed in the most recent meeting"
                      placement="top"
                      arrow
                    >
                      <span className="h-2.5 w-2.5 rounded-full bg-secondary" />
                    </Tooltip>
                  )}
                  {!pcr_id && pcrHref && <LegacyPCRIcon />}
                </>
              )}
            </div>
          </div>
        )
      },
    },
    {
      headerName: pcrFieldsMapping.status,
      field: 'status',
      tooltipField: 'status',
      minWidth: 80,
    },
    ...(view !== 'projects'
      ? [
          {
            headerName: pcrFieldsMapping.pcr_status,
            field: 'pcr_status',
            tooltipField: 'pcr_status',
            cellRenderer: (props: ICellRendererParams) =>
              props.value && (
                <div className="inline-flex max-w-full items-center gap-1">
                  <span className="w-14 truncate text-center">
                    {props.value}
                  </span>
                  <IoEllipse color={pcrStatusColors[props.value]} size={12} />
                </div>
              ),
          },
        ]
      : []),
    {
      headerName: pcrFieldsMapping.country,
      field: 'country',
      tooltipField: 'country',
      minWidth: 150,
    },
    {
      headerName: pcrFieldsMapping.lead_agency,
      field: 'lead_agency',
      tooltipField: 'lead_agency',
    },
    {
      headerName: pcrFieldsMapping.cluster,
      field: 'cluster',
      tooltipField: 'cluster',
      minWidth: 150,
    },
    {
      headerName: pcrFieldsMapping.project_type,
      field: 'project_type',
      tooltipField: 'project_type',
    },
    {
      headerName: pcrFieldsMapping.sector,
      field: 'sector',
      tooltipField: 'sector',
    },
    {
      headerName: pcrFieldsMapping.subsectors,
      field: 'subsectors',
      tooltipField: 'subsectors',
      minWidth: 200,
    },
    ...(view !== 'projects'
      ? [
          {
            headerName: pcrFieldsMapping.pcr_submission_date,
            valueGetter: (params: ValueGetterParams) =>
              formatDate(params.data.pcr_submission_date),
            tooltipValueGetter: (params: ITooltipParams) => params.value,
          },
          {
            headerName: pcrFieldsMapping.pcr_approval_date,
            valueGetter: (params: ValueGetterParams) =>
              formatDate(params.data.pcr_approval_date),
            tooltipValueGetter: (params: ITooltipParams) => params.value,
            minWidth: 140,
          },
        ]
      : []),
  ],
  defaultColDef,
})

export default getColumnDefs
