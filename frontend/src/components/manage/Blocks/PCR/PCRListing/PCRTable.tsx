import { useContext, useMemo, useRef } from 'react'

import Loading from '@ors/components/theme/Loading/Loading'
import ViewTable from '@ors/components/manage/Form/ViewTable'
import {
  getPaginationPageSize,
  getPaginationSelectorOpts,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import getColumnDefs from './schema'
import { PCRTableProps } from '../interfaces'

const PCRTable = ({
  view,
  pcrProjects,
  selectedRow,
  setSelectedRow,
}: PCRTableProps) => {
  const gridRef = useRef(null)

  const { canEditPCR } = useContext(PermissionsContext)

  const { results = [], loading, loaded, count, setParams } = pcrProjects

  const paginationPageSize = getPaginationPageSize(count, 50)
  const paginationPageSizeSelectorOpts = getPaginationSelectorOpts(count, 200)

  const pcrProjectsData = useMemo(
    () =>
      results.map((metaproject) => {
        const projects = [...metaproject.projects]

        return {
          ...metaproject,
          projects,
          isMetaproject: true,
          isExpanded: false,
          metaprojectId: metaproject.id,
          ...(metaproject.type === 'Multi-year agreement'
            ? { title: metaproject.umbrella_code ?? 'N/A' }
            : { ...projects[0] }),
        }
      }),
    [results],
  )

  const { defaultColDef, columnDefs } = getColumnDefs(
    pcrProjectsData,
    selectedRow,
    setSelectedRow,
    view,
    canEditPCR,
  )

  return (
    <>
      <Loading
        className="!fixed bg-action-disabledBackground"
        active={loading}
      />
      {loaded && (
        <ViewTable
          gridRef={gridRef}
          getRowId={(params) =>
            `${params.data.isMetaproject ? 'metaproject' : 'project'}-${params.data.id}`
          }
          rowClassRules={{
            'pcr-metaproject': (params) => params.data.isMetaproject,
            'pcr-expanded-metaproject': (params) => params.data.isExpanded,
          }}
          domLayout="normal"
          className="projects-table pcr-listing"
          rowData={pcrProjectsData}
          rowCount={count}
          rowBuffer={100}
          rowsVisible={90}
          tooltipShowDelay={200}
          components={{
            agColumnHeader: undefined,
            agTextCellRenderer: undefined,
          }}
          suppressScrollOnNewData={true}
          resizeGridOnRowUpdate={true}
          enablePagination={true}
          paginationPageSizeSelector={paginationPageSizeSelectorOpts}
          onPaginationChanged={({ page, rowsPerPage }) => {
            setParams({
              limit: rowsPerPage,
              offset: page * rowsPerPage,
            })
          }}
          {...{
            defaultColDef,
            columnDefs,
            loaded,
            loading,
            paginationPageSize,
          }}
        />
      )}
    </>
  )
}

export default PCRTable
