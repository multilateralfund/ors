import { formatDate } from '@ors/components/manage/Blocks/AnnualProgressReport/utils'
import { Pagination } from '@ors/components/ui/Pagination/Pagination'
import { pcrFieldsMapping, initialFilters } from '../constants'
import { PCRLogColumnType } from './listingInterfaces'
import { pcrStatusColors } from './listingConstants'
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

const columns: PCRLogColumnType[] = [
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
      <div className="inline-flex items-start gap-1.5">
        <span>{description}</span>
        {lock_action && (
          <Tooltip title={lock_action} placement="top" arrow>
            <span className="mt-0.5 inline-flex shrink-0">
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
    label: pcrFieldsMapping.status,
    getValue: ({ status }) =>
      status ? (
        <Tooltip title={status} placement="top" arrow>
          <span className="inline-flex">
            <IoEllipse color={pcrStatusColors[status]} size={12} />
          </span>
        </Tooltip>
      ) : (
        '-'
      ),
  },
  {
    id: 'version',
    label: 'Version',
    getValue: (item) => item.version ?? '-',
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

  const limit = params.limit || initialFilters.limit
  const currentPage = Math.floor((params.offset || 0) / limit) + 1
  const totalPages = Math.ceil(count / limit)

  const skeletonRowsCount = results.length || limit

  const ordering = params.ordering || '-created_at'
  const orderBy = ordering.replace(/^-/, '')
  const order = ordering.startsWith('-') ? 'desc' : 'asc'

  const onSort = (field: string) => {
    const isSortedAsc = orderBy === field && order === 'asc'

    setParams({ ordering: isSortedAsc ? `-${field}` : field, offset: 0 })
  }

  return (
    <div className="flex flex-col gap-6">
      <Box className="SimpleTable w-0 min-w-full py-2">
        <TableContainer>
          <Table
            aria-label="PCR submissions log"
            className="min-w-[60rem]"
            size="small"
          >
            <TableHead className="select-none uppercase">
              <TableRow>
                {map(columns, ({ id, label, sortable }) => {
                  const isSorted = orderBy === id

                  return (
                    <TableCell
                      key={id}
                      align="center"
                      sortDirection={isSorted ? order : false}
                    >
                      {sortable ? (
                        <TableSortLabel
                          active={isSorted}
                          direction={isSorted ? order : 'asc'}
                          onClick={() => onSort(id)}
                          sx={{
                            '& .MuiTableSortLabel-icon': {
                              position: 'absolute',
                              left: '100%',
                            },
                          }}
                        >
                          {label}
                        </TableSortLabel>
                      ) : (
                        label
                      )}
                    </TableCell>
                  )
                })}
              </TableRow>
            </TableHead>
            <TableBody>
              {data === undefined || loading ? (
                times(skeletonRowsCount, (index) => (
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
      {totalPages > 1 && (
        <div className="flex justify-center">
          <Pagination
            page={currentPage}
            count={totalPages}
            loading={loading}
            onPaginationChanged={(newPage) => {
              setParams({ offset: ((newPage || 1) - 1) * limit })
            }}
          />
        </div>
      )}
    </div>
  )
}

export default PCRSubmissionLog
