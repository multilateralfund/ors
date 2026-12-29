import { useContext, useMemo } from 'react'

import ViewTable from '@ors/components/manage/Form/ViewTable'
import Loading from '@ors/components/theme/Loading/Loading'
import {
  getPaginationPageSize,
  getPaginationSelectorOpts,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import getColumnDefs from './schema'
import { PCRTableProps } from './listingInterfaces'
import { initialFilters } from '../constants'

const PCRTable = ({
  view,
  pcrProjects,
  selectedRow,
  setSelectedRow,
}: PCRTableProps) => {
  const { canEditPCR } = useContext(PermissionsContext)

  const { results, count, loading, loaded, setParams } = pcrProjects

  const pcrProjectsData = useMemo(
    () =>
      results.map((metaproject) => ({
        ...metaproject,
        metaprojectId: metaproject.id,
        isMetaproject: true,
        isExpanded: false,
        ...(metaproject.type === 'Multi-year agreement'
          ? { title: metaproject.umbrella_code ?? 'N/A' }
          : metaproject.projects[0]),
      })),
    [results],
  )

  const { defaultColDef, columnDefs } = getColumnDefs(
    view,
    canEditPCR,
    selectedRow,
    setSelectedRow,
  )

  const paginationPageSize = getPaginationPageSize(count, initialFilters.limit)
  const paginationPageSizeSelectorOpts = getPaginationSelectorOpts(count, 200)

  return (
    <>
      <Loading
        className="!fixed bg-action-disabledBackground"
        active={loading}
      />
      {loaded && (
        <ViewTable
          domLayout="normal"
          className="projects-table pcr-listing"
          rowClassRules={{
            'pcr-metaproject': (params) => params.data.isMetaproject,
            'pcr-expanded-metaproject': (params) => params.data.isExpanded,
          }}
          getRowId={({ data }) =>
            data.isMetaproject
              ? `metaproject-${data.metaprojectId}`
              : `project-${data.id}`
          }
          rowData={pcrProjectsData}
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
          {...{
            defaultColDef,
            columnDefs,
            loading,
            paginationPageSize,
          }}
        />
      )}
    </>
  )
}

export default PCRTable
