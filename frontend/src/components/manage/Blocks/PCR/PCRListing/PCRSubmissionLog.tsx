import { formatDate } from '@ors/components/manage/Blocks/AnnualProgressReport/utils'
import { Pagination } from '@ors/components/ui/Pagination/Pagination'
import { pcrFieldsMapping, pcrStatusColors } from '../constants'
import { PCRSubmissionLogItem } from '../interfaces'
import { getHistoryUserName } from '../utils'
import { useGetPCRSubmissionLog } from '../hooks/useGetPCRSubmissionLog'

import { FaLock, FaLockOpen } from 'react-icons/fa6'
import { IoEllipse } from 'react-icons/io5'
import { useLocation } from 'wouter'
import { map, times } from 'lodash'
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

type LogColumnType = {
  id: string
  label: string
  sortable?: boolean
  getValue: (item: PCRSubmissionLogItem) => React.ReactNode
}

const columns: LogColumnType[] = [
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
    getValue: (item) =>
      item.umbrella_code ? (
        <span className="underline">{item.umbrella_code}</span>
      ) : (
        '-'
      ),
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
    getValue: ({ description, lock_action }) => (
      <div className="inline-flex items-center gap-1.5">
        <span>{description}</span>
        {lock_action && (
          <Tooltip title={lock_action} placement="top" arrow>
            <span className="inline-flex shrink-0">
              {lock_action === 'Locked' ? (
                <FaLock className="text-rose-800" />
              ) : (
                <FaLockOpen className="text-green-700" />
              )}
            </span>
          </Tooltip>
        )}
      </div>
    ),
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
    getValue: getHistoryUserName,
  },
]

const PCRSubmissionLog = ({
  submissionLog,
}: {
  submissionLog: ReturnType<typeof useGetPCRSubmissionLog>
}) => {
  const [_, setLocation] = useLocation()

  const { data, results, count, loading, params, setParams } = submissionLog

  const limit = params.limit || 50
  const page = Math.floor((params.offset || 0) / limit) + 1
  const pages = Math.ceil((count || 0) / limit)

  const loadingRows = results?.length || limit

  const ordering = params.ordering || '-created_at'
  const orderBy = ordering.replace(/^-/, '')
  const order = ordering.startsWith('-') ? 'desc' : 'asc'

  const onSort = (field: string) => {
    const isAsc = orderBy === field && order === 'asc'

    setParams({ ordering: isAsc ? `-${field}` : field, offset: 0 })
  }

  return (
    <div className="flex flex-col gap-6">
      <Box className="SimpleTable w-0 min-w-full bg-white px-4 py-2">
        <TableContainer>
          <Table
            aria-label="PCR submissions log"
            className="min-w-[60rem]"
            size="small"
          >
            <TableHead className="select-none uppercase">
              <TableRow>
                {map(columns, ({ id, label, sortable }) => (
                  <TableCell
                    key={id}
                    align="center"
                    sortDirection={orderBy === id ? order : false}
                  >
                    {sortable ? (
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
              </TableRow>
            </TableHead>
            <TableBody>
              {!data || loading ? (
                times(loadingRows, (index) => (
                  <TableRow key={index}>
                    {times(columns.length, (cellIndex) => (
                      <TableCell key={cellIndex}>
                        <Skeleton />
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              ) : results.length > 0 ? (
                map(results, (item) => (
                  <TableRow
                    key={item.id}
                    hover
                    className="cursor-pointer"
                    onClick={() =>
                      setLocation(`/pcr/${item.meta_project_id}/${item.pcr_id}`)
                    }
                  >
                    {map(columns, ({ id, getValue }) => (
                      <TableCell key={id} align="center">
                        {getValue(item)}
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              ) : (
                <TableRow>
                  <TableCell align="center" colSpan={columns.length}>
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
            page={page}
            count={pages}
            siblingCount={1}
            loading={loading}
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
