import ViewTable from '@ors/components/manage/Form/ViewTable'
import {
  getPaginationPageSize,
  getPaginationSelectorOpts,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import getColumnDefsProjects from './schemaProjects'
import getColumnDefsPcrDue from './schemaPcrDue'
import { ManagePCRsTableProps } from '../interfaces'
import { initialFilters } from '../constants'

const ManagePCRsTable = (props: ManagePCRsTableProps) => {
  const { results, count, loading, loaded, setParams } = props.pcrProjects

  const { defaultColDef, columnDefs } =
    props.type === 'due'
      ? getColumnDefsPcrDue(props.unmarkProjects, props.updatePcrDueDate)
      : getColumnDefsProjects(
          props.selectedProjectIds,
          props.setSelectedProjectIds,
        )

  const paginationPageSize = getPaginationPageSize(count, initialFilters.limit)
  const paginationPageSizeSelectorOpts = getPaginationSelectorOpts(count, 200)

  return (
    loaded && (
      <ViewTable
        domLayout="autoHeight"
        className="projects-table pcr-listing"
        getRowId={({ data }) => `${data.id}`}
        rowData={results}
        rowCount={count}
        rowBuffer={100}
        rowsVisible={90}
        tooltipShowDelay={200}
        components={{
          agColumnHeader: undefined,
          agTextCellRenderer: undefined,
        }}
        suppressScrollOnNewData
        resizeGridOnRowUpdate
        enablePagination
        paginationPageSizeSelector={paginationPageSizeSelectorOpts}
        onPaginationChanged={({ page, rowsPerPage }) => {
          setParams({ limit: rowsPerPage, offset: page * rowsPerPage })
        }}
        {...{ defaultColDef, columnDefs, loading, paginationPageSize }}
      />
    )
  )
}

export default ManagePCRsTable
