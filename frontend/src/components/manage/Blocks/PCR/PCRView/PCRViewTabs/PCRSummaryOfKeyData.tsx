import { useCallback, useContext, useMemo, useState } from 'react'

import CustomAlert from '@ors/components/theme/Alerts/CustomAlert'
import ViewTable from '@ors/components/manage/Form/ViewTable'
import Link from '@ors/components/ui/Link/Link'
import { SubmitButton } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { Label } from '@ors/components/manage/Blocks/BusinessPlans/BPUpload/helpers'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import {
  SectionTitle,
  SubSectionTitle,
  ProjectSummary,
  EntryIndex,
  NoDataReported,
  booleanDetailItem,
  detailItem,
  dateDetailItem,
  numberDetailItem,
} from './ViewHelperComponents'
import {
  cloneSummaryData,
  getSummaryTableColumnDefs,
} from '../../PCRSubmission/PCRSummaryOfKeyData'
import {
  disposalTypeOptions,
  pcrFieldsMapping,
  substanceValueClassname,
  summaryOfKeyDataNotApplicableFields,
} from '../../constants'
import { PCRResponse, PCRSummaryOfKeyDataType } from '../../interfaces'
import {
  getComputedFields,
  getValueClassName,
  getValueToDisplay,
} from '../../utils'
import { ProjectType } from '@ors/types/api_projects'

import { ColDef, ICellRendererParams } from 'ag-grid-community'
import { HiArrowLongRight } from 'react-icons/hi2'
import { TfiClose } from 'react-icons/tfi'
import { FiEye } from 'react-icons/fi'
import dayjs from 'dayjs'
import cx from 'classnames'
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  IconButton,
  Tabs,
  Tab,
  Divider,
  Typography,
} from '@mui/material'

const createSummaryData = (projectId: number): PCRSummaryOfKeyDataType => ({
  project_id: projectId,
  funds_disbursed: '',
  actual_date_of_completion: '',
  alternative_technologies: [],
  alternative_technologies_not_applicable: false,
  enterprises: [],
  enterprises_not_applicable: false,
  equipments: [],
  equipments_not_applicable: false,
})

const PCRSummaryOfKeyData = () => {
  const {
    pcr: pcrData,
    pcrMetaproject,
    substanceOptions,
  } = useContext(PCRDataContext)
  const pcr = pcrData.data as PCRResponse

  const [crtProjectId, setCrtProjectId] = useState<number | null>(null)
  const [currentTab, setCurrentTab] = useState(0)
  const [summaryData, setSummaryData] =
    useState<PCRSummaryOfKeyDataType | null>(null)
  const {
    data: metaproject,
    loaded: metaprojectLoaded,
    loading,
  } = pcrMetaproject
  const projects = metaproject?.projects ?? []
  const crtProject = projects.find((project) => project.id === crtProjectId)

  const closeDialog = () => {
    setCrtProjectId(null)
    setSummaryData(null)
    setCurrentTab(0)
  }

  const openDialog = useCallback((projectId: number | null | undefined) => {
    if (!projectId) {
      return
    }

    const projectSummaryData =
      pcr.pcr_projects.find((entry) => entry.project_id === projectId) ??
      createSummaryData(projectId)

    setCrtProjectId(projectId)
    setSummaryData(
      cloneSummaryData(projectSummaryData as PCRSummaryOfKeyDataType),
    )
    setCurrentTab(0)
  }, [])

  // Same as the SDGs: the answer, then the rows or "not applicable"
  const renderApplicableAnswer = (
    field: (typeof summaryOfKeyDataNotApplicableFields)[keyof typeof summaryOfKeyDataNotApplicableFields],
  ) => {
    const isApplicable = !summaryData?.[field]

    return (
      <>
        {booleanDetailItem(pcrFieldsMapping[field], isApplicable, {
          labelClassname: 'text-lg text-primary font-semibold',
          valueClassname: cx(
            'rounded-full',
            getValueClassName(isApplicable ? 'Yes' : 'No'),
          ),
        })}
        <Divider className="my-5" />
      </>
    )
  }

  const summaryTableColumnDefs = useMemo<ColDef<ProjectType>[]>(
    () => [
      {
        headerName: 'Project code',
        field: 'code',
        minWidth: 200,
        cellRenderer: (params: ICellRendererParams<ProjectType>) => (
          <div className="flex h-full items-center gap-x-2">
            <IconButton
              aria-label={`View project ${params.data?.code ?? ''}`}
              className="h-7 w-7"
              onClick={() => openDialog(params.data?.id)}
              size="small"
            >
              <FiEye size={16} />
            </IconButton>
            <span
              className="cursor-pointer overflow-hidden text-ellipsis whitespace-nowrap underline"
              onClick={() => openDialog(params.data?.id)}
            >
              {params.value ?? 'N/A'}
            </span>
          </div>
        ),
      },
      ...getSummaryTableColumnDefs(pcr.pcr_projects),
    ],
    [openDialog, pcr.pcr_projects],
  )

  const computedFields = useMemo(
    () => getComputedFields(crtProject, summaryData),
    [crtProject, summaryData],
  )

  return (
    <div className="flex flex-col gap-y-6">
      <SectionTitle>Summary of key data</SectionTitle>
      <CustomAlert
        type="info"
        content={
          <Typography className="text-lg leading-5">
            Click on the first column to view each project.
          </Typography>
        }
      />
      <ViewTable<ProjectType>
        columnDefs={summaryTableColumnDefs}
        defaultColDef={{
          autoHeaderHeight: true,
          cellClass: 'ag-cell-ellipsed ag-cell-centered',
          headerClass: 'ag-text-center',
          resizable: true,
        }}
        enablePagination={false}
        loading={loading || !metaprojectLoaded}
        rowData={projects}
        rowHeight={48}
        suppressCellFocus={true}
        withSeparators={true}
      />

      {crtProject && summaryData && (
        <Dialog
          aria-labelledby="pcr-summary-view-dialog"
          PaperProps={{
            sx: {
              backgroundColor: 'var(--color-primary)',
              borderRadius: '8px !important',
              border: 'none !important',
            },
          }}
          fullWidth={true}
          maxWidth="xl"
          onClose={closeDialog}
          open={true}
          scroll="paper"
        >
          <DialogTitle
            id="pcr-summary-view-dialog-title"
            className="px-6 py-5 text-white"
          >
            <div className="flex items-center justify-between gap-4 text-2xl">
              <span className="min-w-0 break-words">
                {crtProject.code ?? 'N/A'}
              </span>
              <Link
                className="flex h-6 w-6 shrink-0 cursor-pointer justify-center"
                href={null}
              >
                <TfiClose size={18} color="white" onClick={closeDialog} />
              </Link>
            </div>
            <ProjectSummary project={crtProject} />
          </DialogTitle>
          <DialogContent className="p-0">
            <Tabs
              aria-label="summary-of-key-data-view-tabs"
              className="sectionsTabs summaryOfKeyDataTabs px-6"
              variant="scrollable"
              scrollButtons="auto"
              allowScrollButtonsMobile
              TabIndicatorProps={{
                className: 'h-0',
                style: { transitionDuration: '150ms' },
              }}
              value={currentTab}
              onChange={(_, newValue) => setCurrentTab(newValue)}
            >
              <Tab id="general" aria-controls="general" label="General" />
              <Tab
                id="alternative-technology"
                aria-controls="alternative-technology"
                label="Alternative technology"
              />
              <Tab
                id="enterprises"
                aria-controls="enterprises"
                label="Enterprises"
              />
              <Tab id="equipment" aria-controls="equipment" label="Equipment" />
            </Tabs>
            <div className="flex flex-col gap-y-6 bg-white p-6">
              {currentTab === 0 && (
                <div className="flex flex-col">
                  <SubSectionTitle className="!mb-4">Funding</SubSectionTitle>
                  <div className="grid grid-cols-1 gap-x-7 gap-y-4 sm:grid-cols-2 md:grid-cols-3">
                    {numberDetailItem(
                      'Funds approved',
                      (crtProject.funds_approved
                        ? String(crtProject.funds_approved)
                        : null) as string,
                      'decimal',
                    )}
                    {numberDetailItem(
                      'Funds disbursed',
                      (summaryData.funds_disbursed
                        ? String(summaryData.funds_disbursed)
                        : null) as string,
                      'decimal',
                    )}
                  </div>
                  <Divider className="my-5" />
                  <SubSectionTitle className="!mb-4">Schedule</SubSectionTitle>
                  <div className="grid grid-cols-1 gap-x-7 gap-y-4 sm:grid-cols-2 md:grid-cols-3">
                    {dateDetailItem(
                      'Date approved',
                      (crtProject.date_approved as string) ?? '',
                    )}
                    {dateDetailItem(
                      'Planned date of completion',
                      (crtProject.planned_date_of_completion as string) ?? '',
                    )}
                    {dateDetailItem(
                      'Actual date of completion',
                      (summaryData.actual_date_of_completion as string) ?? '',
                    )}
                    {numberDetailItem(
                      'Planned duration (months)',
                      String(computedFields.planned_duration),
                      'number',
                    )}
                    {numberDetailItem(
                      'Actual duration (months)',
                      String(computedFields.actual_duration),
                      'number',
                    )}
                    {numberDetailItem(
                      'Delay (months)',
                      String(computedFields.delay),
                      'number',
                    )}
                  </div>
                </div>
              )}

              {currentTab === 1 && (
                <div className="flex flex-col">
                  {renderApplicableAnswer(
                    'alternative_technologies_not_applicable',
                  )}
                  {summaryData.alternative_technologies_not_applicable ? (
                    <NoDataReported text="Not applicable to this project." />
                  ) : (
                    <>
                      {summaryData.alternative_technologies.length > 0 ? (
                        <div className="flex flex-col gap-y-4">
                          <div className="hidden grid-cols-2 gap-x-7 sm:grid">
                            <Label className="pl-4">
                              Substance converted from
                            </Label>
                            <Label>Substance converted to</Label>
                          </div>
                          {summaryData.alternative_technologies.map(
                            (entry, index) => {
                              const substanceFromValue = getValueToDisplay(
                                substanceOptions,
                                entry.substance_from,
                              )
                              const substanceToValue = getValueToDisplay(
                                substanceOptions,
                                entry.substance_to,
                              )

                              return (
                                <div
                                  key={index}
                                  className="grid grid-cols-1 gap-x-7 gap-y-4 rounded-lg border border-solid border-[#D8DADE] px-4 py-3 sm:grid-cols-2"
                                >
                                  <div className="flex min-w-0 items-center justify-between gap-2 sm:items-start">
                                    {detailItem(
                                      'Substance converted from',
                                      substanceFromValue,
                                      substanceValueClassname,
                                    )}
                                    <HiArrowLongRight
                                      size={40}
                                      className="shrink-0 text-secondary sm:-mt-1.5"
                                    />
                                  </div>
                                  {detailItem(
                                    'Substance converted to',
                                    substanceToValue,
                                    substanceValueClassname,
                                  )}
                                </div>
                              )
                            },
                          )}
                        </div>
                      ) : (
                        <NoDataReported text="No data reported." />
                      )}
                    </>
                  )}
                </div>
              )}

              {currentTab === 2 && (
                <div className="flex flex-col">
                  {renderApplicableAnswer('enterprises_not_applicable')}
                  {summaryData.enterprises_not_applicable ? (
                    <NoDataReported text="Not applicable to this project." />
                  ) : (
                    <>
                      {summaryData.enterprises.length > 0 ? (
                        <TableContainer
                          component={Paper}
                          className="PcrViewTableContainer max-h-[400px] w-0 min-w-full"
                        >
                          <Table
                            stickyHeader
                            className="PcrViewTable !min-w-[600px]"
                          >
                            <TableHead>
                              <TableRow>
                                <TableCell>#</TableCell>
                                <TableCell className="NameColumn">
                                  Name of enterprise
                                </TableCell>
                                <TableCell>Address of enterprise</TableCell>
                              </TableRow>
                            </TableHead>
                            <TableBody>
                              {summaryData.enterprises.map((row, index) => (
                                <TableRow>
                                  <TableCell>
                                    <EntryIndex index={index} />
                                  </TableCell>

                                  <TableCell className="NameColumn w-1/2">
                                    {row.name || '-'}
                                  </TableCell>

                                  <TableCell className="w-1/2">
                                    {row.address || '-'}
                                  </TableCell>
                                </TableRow>
                              ))}
                            </TableBody>
                          </Table>
                        </TableContainer>
                      ) : (
                        <NoDataReported text="No data reported." />
                      )}
                    </>
                  )}
                </div>
              )}

              {currentTab === 3 && (
                <div className="flex flex-col">
                  {renderApplicableAnswer('equipments_not_applicable')}
                  {summaryData.equipments_not_applicable ? (
                    <NoDataReported text="Not applicable to this project." />
                  ) : (
                    <>
                      <SubSectionTitle className="!mb-4">
                        Fate of ODS-BASED PRODUCTION EQUIPMENT - List of
                        equipment rendered unusable (baseline)
                      </SubSectionTitle>
                      {summaryData.equipments.length > 0 ? (
                        <TableContainer
                          component={Paper}
                          className="PcrViewTableContainer max-h-[400px] w-0 min-w-full"
                        >
                          <Table
                            stickyHeader
                            className="PcrViewTable !min-w-[800px]"
                          >
                            <TableHead>
                              <TableRow>
                                <TableCell>#</TableCell>
                                <TableCell className="NameColumn">
                                  Name of equipment
                                </TableCell>
                                <TableCell>Description</TableCell>
                                <TableCell>Disposal type</TableCell>
                                <TableCell>Date of disposal</TableCell>
                              </TableRow>
                            </TableHead>
                            <TableBody>
                              {summaryData.equipments.map((row, index) => {
                                const disposalType = getValueToDisplay(
                                  disposalTypeOptions,
                                  row.disposal_type,
                                )
                                const disposalDate =
                                  row.disposal_date &&
                                  dayjs(row.disposal_date).format('DD/MM/YYYY')

                                return (
                                  <TableRow>
                                    <TableCell>
                                      <EntryIndex index={index} />
                                    </TableCell>
                                    <TableCell className="NameColumn w-1/4">
                                      {row.name || '-'}
                                    </TableCell>
                                    <TableCell className="w-1/4">
                                      {row.description || '-'}
                                    </TableCell>
                                    <TableCell className="w-1/4">
                                      {disposalType || '-'}
                                    </TableCell>
                                    <TableCell className="w-1/4">
                                      {disposalDate || '-'}
                                    </TableCell>
                                  </TableRow>
                                )
                              })}
                            </TableBody>
                          </Table>
                        </TableContainer>
                      ) : (
                        <NoDataReported text="No data reported." />
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          </DialogContent>
          <DialogActions className="px-6 py-3">
            <SubmitButton
              title="Cancel"
              onSubmit={closeDialog}
              className="!border-white bg-white !text-primary hover:border-white hover:bg-white hover:text-primary"
            />
          </DialogActions>
        </Dialog>
      )}
    </div>
  )
}

export default PCRSummaryOfKeyData
