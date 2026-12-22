import { ReactNode } from 'react'

import { PCRFiltersProps, PCRSubmissionLogItem } from '../interfaces'
import { useGetPCRProjects } from '../hooks/useGetPCRProjects'

export type PCRListingViewType = 'projects' | 'drafts' | 'completed'
export type PCRLogViewType = 'all' | 'drafts' | 'completed'
export type PCRViewType = PCRListingViewType | PCRLogViewType

export type PCRViewToggleProps<T extends PCRViewType> = {
  ariaLabel: string
  value: T
  options: { id: T; label: string }[]
  onChange: (value: T) => void
}

export type PCRSelectFilterProps = Pick<
  PCRFiltersProps,
  'filters' | 'optionsByField' | 'handleFilterChange' | 'handleParamsChange'
> & { field: string; filtersByValue: string[] }

export type PCRSelectedRowType = {
  metaprojectId: number
  pcrId: number | null
  editable: boolean
}

export type PCRTableProps = {
  view: PCRListingViewType
  pcrProjects: ReturnType<typeof useGetPCRProjects>
  selectedRow: PCRSelectedRowType | null
  setSelectedRow: (row: PCRSelectedRowType | null) => void
}

export type PCRLogColumnType = {
  id: string
  label: string
  sortable?: boolean
  getValue: (item: PCRSubmissionLogItem) => ReactNode
}
