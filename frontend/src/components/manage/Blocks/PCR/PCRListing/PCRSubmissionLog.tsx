import Link from '@ors/components/ui/Link/Link'
import { Pagination } from '@ors/components/ui/Pagination/Pagination'
import { formatDate } from '@ors/components/manage/Blocks/AnnualProgressReport/utils'
import { useGetPCRSubmissionLog } from '../hooks/useGetPCRSubmissionLog'
import { PCRSubmissionLogItem } from '../interfaces'
import { pcrFieldsMapping, pcrStatusColors } from '../constants'

import {
  Box,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TableSortLabel,
  Tooltip,
} from '@mui/material'
import { IoEllipse } from 'react-icons/io5'
import { FiEdit, FiEye } from 'react-icons/fi'
import { map, times } from 'lodash'

type LogColumn = {
  id: string
  label: string
  sortable?: boolean
  getValue: (item: PCRSubmissionLogItem) => React.ReactNode
}

const getUserName = ({ user }: PCRSubmissionLogItem) =>
  [user?.first_name, user?.last_name].filter(Boolean).join(' ') ||
  user?.username

const columns: LogColumn[] = [
  {
    id: 'created_at',
    label: 'Date',
    sortable: true,
    getValue: (item) => formatDate(item.created_at, 'DD/MM/YYYY HH:mm'),
  },
  {
    id: 'umbrella_code',
    label: pcrFieldsMapping.metacode,
    sortable: true,
    getValue: (item) => item.umbrella_code ?? '-',
  },
  {
    id: 'country',
    label: pcrFieldsMapping.country,
    sortable: true,
    getValue: (item) => item.country ?? '-',
  },
  {
    id: 'lead_agency',
    label: pcrFieldsMapping.lead_agency,
    sortable: true,
    getValue: (item) => item.lead_agency ?? '-',
  },
  {
    id: 'description',
    label: 'Event',
    getValue: (item) => item.description,
  },
  {
    id: 'status',
    label: 'Status',
    getValue: (item) => (
      <Tooltip title={item.status} placement="top" arrow>
        <span className="inline-flex">
          <IoEllipse color={pcrStatusColors[item.status]} size={12} />
        </span>
      </Tooltip>
    ),
  },
  {
    id: 'version',
    label: 'Version',
    getValue: (item) => item.version,
  },
  {
    id: 'user',
    label: 'User',
    getValue: getUserName,
  },
]

const PCRSubmissionLog = ({
  logApi,
}: {
  logApi: ReturnType<typeof useGetPCRSubmissionLog>
}) => {
  const { data, results, count, loading, params, setParams } = logApi

  const limit = params.limit || 50
  const page = Math.floor((params.offset || 0) / limit) + 1
  const pages = Math.ceil((count || 0) / limit)

  const ordering: string = params.ordering || '-created_at'
  const orderBy = ordering.replace(/^-/, '')
  const order = ordering.startsWith('-') ? 'desc' : 'asc'

  const onSort = (field: string) => {
    const isAsc = orderBy === field && order === 'asc'
    setParams({ ordering: isAsc ? `-${field}` : field, offset: 0 })
  }

  return (
    <div className="flex flex-col gap-6">
      <Box className="SimpleTable bg-white px-0 py-2 lg:px-4">
        <TableContainer>
          <Table aria-label="PCR submissions log" size="small">
            <TableHead className="select-none uppercase">
              <TableRow>
                {map(columns, ({ id, label, sortable }) => (
                  <TableCell
                    key={id}
                    align="center"
                    sortDirection={orderBy === id ? order : false}
                  >
                    {sortable ? (
                      // The sort arrow is positioned outside of the label, so the
                      // header text is centered like the column values
                      <TableSortLabel
                        className="relative [&_.MuiTableSortLabel-icon]:absolute [&_.MuiTableSortLabel-icon]:left-full"
                        active={orderBy === id}
                        direction={orderBy === id ? order : 'asc'}
                        onClick={() => onSort(id)}
                      >
                        {label}
                      </TableSortLabel>
                    ) : (
                      label
                    )}
                  </TableCell>
                ))}
                <TableCell align="center">Action</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {!data || loading ? (
                times(10, (index) => (
                  <TableRow key={index}>
                    {times(columns.length + 1, (cellIndex) => (
                      <TableCell key={cellIndex}>
                        <Skeleton />
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              ) : results.length > 0 ? (
                map(results, (item) => (
                  <TableRow key={item.id} tabIndex={-1}>
                    {map(columns, ({ id, getValue }) => (
                      <TableCell key={id} align="center">
                        {getValue(item)}
                      </TableCell>
                    ))}
                    <TableCell align="center">
                      <div className="flex items-center justify-center">
                        <Link
                          className="inline-flex p-2 hover:text-secondary"
                          href={`/pcr/${item.meta_project_id}/${item.pcr_id}`}
                          underline="none"
                        >
                          <FiEye size={16} />
                        </Link>
                        {item.pcr_editable && (
                          <>
                            <span>/</span>
                            <Link
                              className="inline-flex p-2 hover:text-secondary"
                              href={`/pcr/${item.meta_project_id}/${item.pcr_id}/edit`}
                              underline="none"
                            >
                              <FiEdit size={16} />
                            </Link>
                          </>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              ) : (
                <TableRow>
                  <TableCell align="center" colSpan={columns.length + 1}>
                    No submissions found.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Box>
      {pages > 1 && (
        <div className="flex items-center justify-center">
          <Pagination
            count={pages}
            page={page}
            loading={loading}
            siblingCount={1}
            onPaginationChanged={(newPage) => {
              setParams({ limit, offset: ((newPage || 1) - 1) * limit })
            }}
          />
        </div>
      )}
    </div>
  )
}

export default PCRSubmissionLog
