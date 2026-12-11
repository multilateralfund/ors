import { ChangeEvent, useCallback, useContext, useMemo, useState } from 'react'

import SectionErrorIndicator from '@ors/components/ui/SectionTab/SectionErrorIndicator'
import CustomAlert from '@ors/components/theme/Alerts/CustomAlert'
import Link from '@ors/components/ui/Link/Link'
import { Label } from '@ors/components/manage/Blocks/BusinessPlans/BPUpload/helpers'
import {
  SubmitButton,
  ErrorsList,
  FieldErrorIndicator,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import {
  disabledClassName,
  textAreaClassname,
} from '@ors/components/manage/Blocks/ProjectsListing/constants'
import {
  DateInput,
  FormattedNumberInput,
} from '@ors/components/manage/Blocks/Replenishment/Inputs'
import { STYLE } from '@ors/components/manage/Blocks/Replenishment/Inputs/constants'
import SimpleInput from '@ors/components/manage/Blocks/Section/ReportInfo/SimpleInput'
import ViewTable from '@ors/components/manage/Form/ViewTable'
import Field from '@ors/components/manage/Form/Field'
import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import { SectionApplyingSelection } from './EditHelperComponents'
import {
  SubSectionTitle,
  ProjectSummary,
} from '../PCRView/PCRViewTabs/ViewHelperComponents'
import { useEditPCR } from '../PCREdit/useEditPCR'
import { ApiSubstance } from '@ors/types/api_substances'
import { ProjectType } from '@ors/types/api_projects'
import {
  groupSummaryOfKeyDataErrors,
  getSummaryOfKeyDataErrors,
  formatErrors,
  checkHasErrors,
  hasSectionErrors,
  formatDate,
  formatNumberProjectValue,
  getComputedFields,
  getEnterpriseAddresses,
  isProjectNotApproved,
  getNumberPasteHandler,
  alignSummaryOfKeyDataErrors,
  mergeSaveErrors,
  keepFormMessages,
} from '../utils'
import {
  pcrFieldsMapping,
  summaryOfKeyDataField,
  summaryOfKeyDataNotApplicableFields,
  disposalTypeOptions,
  notApprovedProjectMessage,
  defaultSummaryOfKeyDataErrors,
} from '../constants'
import {
  PCRData,
  PCRSummaryOfKeyDataType,
  PCRAlternativeTechnologyType,
  PCREnterpriseType,
  PCREquipmentType,
} from '../interfaces'

import { filter, find, findIndex, map, omit } from 'lodash'
import { TfiClose } from 'react-icons/tfi'
import { IoTrash } from 'react-icons/io5'
import { FiEdit } from 'react-icons/fi'
import cx from 'classnames'
import dayjs from 'dayjs'
import {
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  CircularProgress,
  Divider,
  IconButton,
  Tab,
  Tabs,
  TextareaAutosize,
  Typography,
} from '@mui/material'
import {
  ColDef,
  ICellRendererParams,
  ValueGetterParams,
} from 'ag-grid-community'

type SubstanceOption = ApiSubstance & { label: string }
type DisposalTypeOption = { id: number; name: string; label: string }

const createAlternativeTechnology = (): PCRAlternativeTechnologyType => ({
  substance_from: null,
  substance_to: null,
})

const createEnterprise = (): PCREnterpriseType => ({
  name: '',
  address: '',
})

const createEquipment = (): PCREquipmentType => ({
  name: '',
  description: '',
  disposal_date: '',
  disposal_type: null,
})

export const createSummaryData = (
  project: Pick<ProjectType, 'id' | 'actual_date_of_completion'>,
): PCRSummaryOfKeyDataType => ({
  project_id: project.id,
  funds_disbursed: '',
  actual_date_of_completion: project.actual_date_of_completion ?? '',
  alternative_technologies_not_applicable: false,
  alternative_technologies: [],
  enterprises_not_applicable: false,
  enterprises: [],
  equipments_not_applicable: false,
  equipments: [],
})

export const cloneSummaryData = (
  data: PCRSummaryOfKeyDataType,
): PCRSummaryOfKeyDataType => ({
  ...data,
  alternative_technologies: data.alternative_technologies.map((entry) => ({
    ...entry,
  })),
  enterprises: data.enterprises.map((entry) => ({ ...entry })),
  equipments: data.equipments.map((entry) => ({ ...entry })),
})

export const formatProjectValue = (value: unknown): string => {
  if (value === null || value === undefined) {
    return ''
  }

  if (typeof value === 'string' || typeof value === 'number') {
    return String(value)
  }

  if (Array.isArray(value)) {
    return value.map(formatProjectValue).filter(Boolean).join(', ')
  }

  if (typeof value === 'object') {
    const objectValue = value as Record<string, unknown>

    return formatProjectValue(
      objectValue.name ?? objectValue.code ?? objectValue.label,
    )
  }

  return ''
}

const ComputedField = ({
  label,
  value,
  digits,
}: {
  label: string
  value: number
  digits?: number
}) => (
  <div>
    <Label>{label}</Label>
    <FormattedNumberInput
      id={label}
      className={cx('!m-0 w-40', disabledClassName)}
      value={value}
      withoutDefaultValue={true}
      decimalDigits={digits ?? 0}
      disabled={true}
    />
  </div>
)

const ComputedDateField = ({
  label,
  value,
}: {
  label: string
  value: string
}) => (
  <div>
    <Label>{label}</Label>
    <DateInput
      id={label}
      className={cx('!m-0 w-40 grow-0', disabledClassName)}
      value={value}
      formatValue={(value) => dayjs(value).format('DD/MM/YYYY')}
      disabled={true}
    />
  </div>
)

const SubstanceSelect = ({
  id,
  label,
  onChange,
  options,
  value,
}: {
  id: string
  label?: string
  onChange: (value: number | null) => void
  options: SubstanceOption[]
  value: number | null
}) => (
  <div className="min-w-0 max-sm:w-[min(14rem,100%)] sm:min-w-64">
    {label && <Label htmlFor={id}>{label}</Label>}
    <Field
      id={id}
      widget="autocomplete"
      options={options}
      value={options.find((option) => option.id === value) ?? null}
      onChange={(_, option: any) => onChange(option?.id ?? null)}
      getOptionLabel={(option: any) => option?.name ?? ''}
      isOptionEqualToValue={(option: any, selected: any) =>
        option.id === selected.id
      }
      FieldProps={{ className: 'BPListUpload mb-0 w-full' }}
    />
  </div>
)

const DisposalTypeSelect = ({
  id,
  label,
  labelClassName,
  onChange,
  options,
  value,
  errors,
}: {
  id: string
  label: string
  labelClassName?: string
  onChange: (value: number | null) => void
  options: DisposalTypeOption[]
  value: number | null
  errors: Record<string, any>
}) => (
  <div className="w-full min-w-0">
    <div className={labelClassName}>
      <Label htmlFor={id}>{label}</Label>
    </div>
    <div className="flex items-center">
      <Field
        id={id}
        widget="autocomplete"
        options={options}
        value={options.find((option) => option.id === value) ?? null}
        onChange={(_, option: any) => onChange(option?.id ?? null)}
        getOptionLabel={(option: any) => option?.name ?? ''}
        isOptionEqualToValue={(option: any, selected: any) =>
          option.id === selected.id
        }
        FieldProps={{ className: 'BPListUpload mb-0 w-full' }}
      />
      <div className="w-7 shrink-0">
        <FieldErrorIndicator errors={errors} field="disposal_type" />
      </div>
    </div>
  </div>
)

export const getSummaryTableColumnDefs = (
  pcrProjects: {
    project_id: number
    funds_disbursed?: string | null
    actual_date_of_completion?: string | null
  }[],
) => [
  {
    headerName: 'Type',
    minWidth: 140,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatProjectValue(params.data?.project_type),
  },
  {
    headerName: 'Sector',
    minWidth: 140,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatProjectValue(params.data?.sector),
  },
  {
    headerName: 'Agency',
    minWidth: 120,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatProjectValue(params.data?.agency),
  },
  {
    headerName: 'Tranche(s)',
    minWidth: 70,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatProjectValue(params.data?.tranche),
  },
  {
    headerName: 'Date approved',
    minWidth: 90,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatProjectValue(formatDate(params.data?.date_approved)),
  },
  {
    headerName: 'Actual date of completion',
    minWidth: 145,
    valueGetter: (params: ValueGetterParams<ProjectType>) => {
      const pcrProject = find(pcrProjects, { project_id: params.data?.id })

      return formatProjectValue(
        formatDate(
          pcrProject
            ? pcrProject.actual_date_of_completion
            : params.data?.actual_date_of_completion,
        ),
      )
    },
  },
  {
    headerName: 'Funds approved',
    minWidth: 105,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(params.data?.funds_approved, 2, 2),
  },
  {
    headerName: 'Funds disbursed',
    minWidth: 105,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(
        find(pcrProjects, { project_id: params.data?.id })?.funds_disbursed,
        2,
        2,
      ),
  },
  {
    headerName: 'ODP phase-out (Approved)',
    minWidth: 120,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(params.data?.odp_phase_out_approved, 1, 1),
  },
  {
    headerName: 'ODP phase-out (Actual)',
    minWidth: 120,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(params.data?.odp_phase_out_actual, 1, 1),
  },
  {
    headerName: 'HFCs phased-down\n(CO₂ eq-tonnes) (Approved)',
    headerClass: 'ag-text-center [&_.ag-header-cell-text]:whitespace-pre-line',
    minWidth: 160,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(params.data?.hfc_phase_down_co2_approved, 0, 0),
  },
  {
    headerName: 'HFCs phased-down\n(CO₂ eq-tonnes) (Actual)',
    headerClass: 'ag-text-center [&_.ag-header-cell-text]:whitespace-pre-line',
    minWidth: 160,
    valueGetter: (params: ValueGetterParams<ProjectType>) =>
      formatNumberProjectValue(params.data?.hfc_phase_down_co2_actual, 0, 0),
  },
]

const disabledButtonClassname = '!bg-[#e0e0e0] !text-[#a6a6a6]'

const PCRSummaryOfKeyData = ({ mode = 'add' }: { mode?: string }) => {
  const {
    PCRData,
    pcrMetaproject,
    substanceOptions,
    setPCRData,
    errors,
    setErrors,
  } = useContext(PCRDataContext)
  const [editingProjectId, setEditingProjectId] = useState<number | null>(null)
  const [currentTab, setCurrentTab] = useState(0)
  const [draftSummaryData, setDraftSummaryData] =
    useState<PCRSummaryOfKeyDataType | null>(null)
  const [draftErrors, setDraftErrors] = useState<Record<string, any>>({})
  const [isSaving, setIsSaving] = useState(false)

  const editPCR = useEditPCR(setIsSaving)

  const {
    data: metaproject,
    loaded: metaprojectLoaded,
    loading,
  } = pcrMetaproject
  const projects = useMemo(
    () => metaproject?.projects ?? [],
    [metaproject?.projects],
  )

  const summaryOfKeyDataErrors = errors.summary_of_key_data
  const projectsErrors = summaryOfKeyDataErrors[summaryOfKeyDataField]
  const projectErrorIndex = PCRData.summary_of_key_data.findIndex(
    (entry) => entry.project_id === editingProjectId,
  )

  const groupedErrors = useMemo(
    () =>
      !!editingProjectId && !!draftSummaryData
        ? groupSummaryOfKeyDataErrors(
            {
              [editingProjectId]: [
                {
                  errors: getSummaryOfKeyDataErrors(
                    draftSummaryData,
                    draftErrors,
                    isProjectNotApproved(
                      projects.find(({ id }) => id === editingProjectId),
                    ),
                  ),
                },
              ],
            },
            editingProjectId,
          )
        : defaultSummaryOfKeyDataErrors,
    [editingProjectId, draftSummaryData, draftErrors, projects],
  )

  const formattedErrors = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(groupedErrors).map(([key, value]) => [
          key,
          formatErrors(value, undefined, key),
        ]),
      ),
    [groupedErrors],
  )

  const notApprovedErrors = isProjectNotApproved(
    projects.find(({ id }) => id === editingProjectId),
  )
    ? formatErrors({ project_submission_status: [notApprovedProjectMessage] })
    : []

  const getTabErrors = (tab: string) => [
    ...notApprovedErrors,
    ...(formattedErrors[tab] ?? []),
  ]

  const { alternativeTechnologiesErrors, enterprisesErrors, equipmentsErrors } =
    useMemo(
      () => ({
        alternativeTechnologiesErrors:
          groupedErrors.alternative_technologies?.alternative_technologies,
        enterprisesErrors: groupedErrors.enterprises?.enterprises,
        equipmentsErrors: groupedErrors.equipments?.equipments,
      }),
      [groupedErrors],
    )

  const editingProject = projects.find(
    (project) => project.id === editingProjectId,
  )

  const getSummaryData = useCallback(
    (projectId: number) =>
      PCRData.summary_of_key_data.find(
        (entry) => entry.project_id === projectId,
      ) ??
      createSummaryData(
        projects.find(({ id }) => id === projectId) ?? { id: projectId },
      ),
    [PCRData.summary_of_key_data, projects],
  )
  const summaryData = draftSummaryData

  const closeDialog = () => {
    setEditingProjectId(null)
    setDraftSummaryData(null)
    setDraftErrors({})
    setCurrentTab(0)
  }

  const openDialog = useCallback(
    (projectId: number | null | undefined) => {
      if (!projectId) {
        return
      }
      setEditingProjectId(projectId)
      setDraftSummaryData(cloneSummaryData(getSummaryData(projectId)))
      setDraftErrors(projectsErrors[projectId]?.[0]?.errors ?? {})
      setCurrentTab(0)
    },
    [getSummaryData, projectsErrors],
  )

  const saveSummaryData = async () => {
    if (!editingProjectId || !draftSummaryData) {
      closeDialog()
      return
    }

    const applyDraftSummaryData = (previousData: PCRData) => {
      const sectionData = previousData.summary_of_key_data ?? []
      const projectDataIndex = sectionData.findIndex(
        (entry) => entry.project_id === editingProjectId,
      )

      const formattedDraftSummaryData = {
        ...draftSummaryData,
        hasSavedData: true,
      }

      const summaryOfKeyData =
        projectDataIndex === -1
          ? [...sectionData, formattedDraftSummaryData]
          : sectionData.map((entry, index) =>
              index === projectDataIndex ? formattedDraftSummaryData : entry,
            )

      const currentAddresses = previousData.overview?.addresses ?? ''
      const shouldUpdateAddresses =
        currentAddresses === '' ||
        currentAddresses === getEnterpriseAddresses(sectionData)

      return {
        ...previousData,
        summary_of_key_data: summaryOfKeyData,
        ...(shouldUpdateAddresses && {
          overview: {
            ...previousData.overview,
            addresses: getEnterpriseAddresses(summaryOfKeyData),
          },
        }),
      }
    }

    if (mode === 'edit') {
      const updatedData = applyDraftSummaryData(PCRData)

      const isSaved = await editPCR(true, 'summary_of_key_data', {
        pcrData: updatedData,
        onErrors: (saveErrors) => {
          const projectIndex = findIndex(
            updatedData.summary_of_key_data,
            (entry) => entry.project_id === editingProjectId,
          )

          const projectSaveErrors = alignSummaryOfKeyDataErrors(
            saveErrors,
            updatedData.summary_of_key_data,
          )[summaryOfKeyDataField]?.[projectIndex]

          setDraftErrors((prevErrors) =>
            mergeSaveErrors(prevErrors, projectSaveErrors ?? {}),
          )
        },
      })

      if (!isSaved) {
        return
      }
    }

    setPCRData(
      applyDraftSummaryData,
      mode === 'edit' ? undefined : 'summary_of_key_data',
    )

    if (projectErrorIndex !== -1) {
      const projectErrors =
        mode === 'edit' ? keepFormMessages(draftErrors) : draftErrors

      setErrors((prevData: Record<string, any[]>) => ({
        ...prevData,
        pcr_projects: map(prevData.pcr_projects, (error, errorIndex) =>
          errorIndex === projectErrorIndex ? projectErrors : error,
        ),
      }))
    }

    closeDialog()
  }

  const summaryTableColumnDefs = useMemo<ColDef<ProjectType>[]>(
    () => [
      {
        headerName: 'Project code',
        field: 'code',
        minWidth: 200,
        cellRenderer: (params: ICellRendererParams<ProjectType>) => {
          const hasErrors = find(
            Object.entries(projectsErrors),
            ([key, value]: [string, { errors: Record<string, any> }[]]) =>
              Number(key) === params.data?.id &&
              Object.values(value[0].errors).some(checkHasErrors),
          )

          return (
            <div className="flex h-full items-center gap-x-1">
              <IconButton
                aria-label={`Edit project ${params.data?.code ?? ''}`}
                className="h-7 w-7"
                onClick={() => openDialog(params.data?.id)}
                size="small"
              >
                <FiEdit size={16} />
              </IconButton>
              <span
                className="cursor-pointer overflow-hidden text-ellipsis whitespace-nowrap underline"
                onClick={() => openDialog(params.data?.id)}
              >
                {params.value ?? 'N/A'}
              </span>
              {!!hasErrors && <SectionErrorIndicator errors={[]} />}
            </div>
          )
        },
      },
      ...getSummaryTableColumnDefs(PCRData.summary_of_key_data),
    ],
    [openDialog, summaryOfKeyDataErrors, PCRData.summary_of_key_data],
  )

  const TabLabel = ({ field, label }: { field: string; label: string }) => {
    const tabErrors = groupedErrors[field as keyof typeof groupedErrors]

    return (
      <div className="relative flex items-center justify-between gap-x-2">
        <div className="leading-tight">{label}</div>
        {(notApprovedErrors.length > 0 ||
          (!!tabErrors && hasSectionErrors(tabErrors))) && (
          <SectionErrorIndicator errors={[]} />
        )}
      </div>
    )
  }

  const updateSummaryData = (
    updater: (data: PCRSummaryOfKeyDataType) => PCRSummaryOfKeyDataType,
  ) => {
    setDraftSummaryData((currentData) =>
      currentData ? updater(currentData) : currentData,
    )
  }

  const SectionApplicable = (
    field: (typeof summaryOfKeyDataNotApplicableFields)[keyof typeof summaryOfKeyDataNotApplicableFields],
  ) => {
    const isNotApplicable = !!summaryData?.[field]

    const setNotApplicable = (value: boolean) =>
      updateSummaryData((projectData) => ({ ...projectData, [field]: value }))

    return (
      <div className="flex flex-col">
        <span className="text-lg font-semibold text-primary">
          {pcrFieldsMapping[field]}
        </span>
        <div className="mt-1.5 flex flex-wrap items-center gap-3">
          <SectionApplyingSelection
            value={!isNotApplicable}
            onChange={(isApplicable) => setNotApplicable(!isApplicable)}
          />
        </div>
      </div>
    )
  }

  const setFundsDisbursed = (value: string) => {
    if (isNaN(Number(value))) {
      return
    }

    updateSummaryData((projectData) => ({
      ...projectData,
      funds_disbursed: value,
    }))
  }

  const updateAlternativeTechnology = (
    index: number,
    field: keyof PCRAlternativeTechnologyType,
    value: number | null,
  ) => {
    updateSummaryData((projectData) => ({
      ...projectData,
      alternative_technologies: projectData.alternative_technologies.map(
        (entry, entryIndex) =>
          entryIndex === index ? { ...entry, [field]: value } : entry,
      ),
    }))
  }

  const updateEnterprise = (
    index: number,
    field: keyof PCREnterpriseType,
    value: string,
  ) => {
    updateSummaryData((projectData) => ({
      ...projectData,
      enterprises: projectData.enterprises.map((entry, entryIndex) =>
        entryIndex === index ? { ...entry, [field]: value } : entry,
      ),
    }))
  }
  const updateEquipment = (
    index: number,
    field: keyof PCREquipmentType,
    value: PCREquipmentType[typeof field],
  ) => {
    updateSummaryData((projectData) => ({
      ...projectData,
      equipments: projectData.equipments.map((entry, entryIndex) =>
        entryIndex === index ? { ...entry, [field]: value } : entry,
      ),
    }))
  }

  const updateErrors = (field: string, index: number) => {
    setDraftErrors((prevErrors) => {
      const filteredErrors = filter(
        prevErrors[field],
        (_, entryErrorIndex) => Number(entryErrorIndex) !== index,
      )

      return filteredErrors.some(checkHasErrors)
        ? { ...prevErrors, [field]: filteredErrors }
        : omit(prevErrors, field)
    })
  }

  const computedFields = useMemo(
    () => getComputedFields(editingProject, draftSummaryData),
    [editingProject, draftSummaryData],
  )

  return (
    <div className="flex flex-col gap-y-6">
      <CustomAlert
        type="info"
        content={
          <Typography className="text-lg leading-5">
            Click on the first column to edit each project.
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

      {editingProject && summaryData && (
        <Dialog
          aria-labelledby="pcr-summary-edit-dialog"
          PaperProps={{
            sx: {
              backgroundColor: 'var(--color-primary)',
              borderRadius: '8px !important',
              border: 'none !important',
            },
          }}
          fullWidth={true}
          maxWidth="xl"
          onClose={() => !isSaving && closeDialog()}
          open={true}
          scroll="paper"
        >
          <DialogTitle
            id="pcr-summary-edit-dialog-title"
            className="px-6 py-5 text-white"
          >
            <div className="flex items-center justify-between gap-4 text-2xl">
              <span className="min-w-0 break-words">
                {editingProject.code ?? 'N/A'}
              </span>
              <Link
                className="flex h-6 w-6 shrink-0 cursor-pointer justify-center"
                href={null}
              >
                <TfiClose size={18} color="white" onClick={closeDialog} />
              </Link>
            </div>
            <ProjectSummary project={editingProject} />
          </DialogTitle>
          <DialogContent className="p-0">
            <Tabs
              aria-label="summary-of-key-data-tabs"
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
              <Tab
                id="general"
                aria-controls="general"
                label={<TabLabel field="general" label="General" />}
              />
              <Tab
                id="alternative-technology"
                aria-controls="alternative-technology"
                label={
                  <TabLabel
                    field="alternative_technologies"
                    label="Alternative technology"
                  />
                }
              />
              <Tab
                id="enterprises"
                aria-controls="enterprises"
                label={<TabLabel field="enterprises" label="Enterprises" />}
              />
              <Tab
                id="equipment"
                aria-controls="equipment"
                label={<TabLabel field="equipments" label="Equipment" />}
              />
            </Tabs>
            <div className="flex flex-col gap-y-6 bg-white p-6">
              {currentTab === 0 && (
                <div>
                  {getTabErrors('general').length > 0 && (
                    <ErrorsList errors={getTabErrors('general')} />
                  )}
                  <div className="flex flex-col">
                    <SubSectionTitle className="!mb-3">Funding</SubSectionTitle>
                    <div className="grid grid-cols-1 gap-x-7 gap-y-4 sm:grid-cols-2 md:grid-cols-3">
                      <ComputedField
                        label="Funds approved"
                        value={editingProject.funds_approved as number}
                        digits={2}
                      />
                      <div>
                        <Label htmlFor={`funds-disbursed-${editingProject.id}`}>
                          Funds disbursed
                        </Label>
                        <div className="flex items-center">
                          <FormattedNumberInput
                            id={`funds-disbursed-${editingProject.id}`}
                            className="!m-0 w-40"
                            value={summaryData.funds_disbursed}
                            withoutDefaultValue={true}
                            onChange={(event) =>
                              setFundsDisbursed(event.target.value)
                            }
                            onPaste={getNumberPasteHandler(setFundsDisbursed)}
                          />
                          <FieldErrorIndicator
                            errors={groupedErrors.general}
                            field="funds_disbursed"
                          />
                        </div>
                      </div>
                    </div>
                    <Divider className="my-5" />
                    <SubSectionTitle className="!mb-3">
                      Schedule
                    </SubSectionTitle>
                    <div className="grid grid-cols-1 gap-x-7 gap-y-4 sm:grid-cols-2 md:grid-cols-3">
                      <ComputedDateField
                        label="Date approved"
                        value={editingProject.date_approved as string}
                      />
                      <ComputedDateField
                        label="Planned date of completion"
                        value={
                          editingProject.planned_date_of_completion as string
                        }
                      />
                      <div>
                        <Label
                          htmlFor={`actual-date-of-completion-${editingProject.id}`}
                        >
                          Actual date of completion
                        </Label>
                        <div className="flex items-center">
                          <div className="w-40">
                            <DateInput
                              id={`actual-date-of-completion-${editingProject.id}`}
                              className="!m-0 w-40 grow-0"
                              value={summaryData.actual_date_of_completion}
                              formatValue={(value) =>
                                dayjs(value).format('DD/MM/YYYY')
                              }
                              onChange={(event) =>
                                updateSummaryData((projectData) => ({
                                  ...projectData,
                                  actual_date_of_completion: event.target.value,
                                }))
                              }
                            />
                          </div>
                          <FieldErrorIndicator
                            errors={groupedErrors.general}
                            field="actual_date_of_completion"
                          />
                        </div>
                      </div>
                      <ComputedField
                        label="Planned duration (months)"
                        value={computedFields.planned_duration}
                      />
                      <ComputedField
                        label="Actual duration (months)"
                        value={computedFields.actual_duration}
                      />
                      <ComputedField
                        label="Delay (months)"
                        value={computedFields.delay}
                      />
                    </div>
                  </div>
                </div>
              )}

              {currentTab === 1 && (
                <div>
                  {getTabErrors('alternative_technologies').length > 0 && (
                    <ErrorsList
                      errors={getTabErrors('alternative_technologies')}
                    />
                  )}
                  {SectionApplicable('alternative_technologies_not_applicable')}
                  {!summaryData.alternative_technologies_not_applicable && (
                    <>
                      <Divider className="my-5" />
                      <div className="flex flex-col">
                        <div className="flex flex-col gap-y-4">
                          {summaryData.alternative_technologies.map(
                            (entry, index) => (
                              <div
                                key={index}
                                className="grid max-w-5xl grid-cols-1 items-end gap-4 md:grid-cols-[18rem_18rem_auto]"
                              >
                                {index > 0 && (
                                  <Divider className="col-span-full md:hidden" />
                                )}
                                <div className="flex flex-col">
                                  <div
                                    className={cx({ 'md:hidden': index !== 0 })}
                                  >
                                    <Label
                                      htmlFor={`substance-from-${editingProject.id}-${index}`}
                                    >
                                      Substance converted from
                                    </Label>
                                  </div>
                                  <div className="flex items-center">
                                    <SubstanceSelect
                                      id={`substance-from-${editingProject.id}-${index}`}
                                      options={substanceOptions}
                                      value={entry.substance_from}
                                      onChange={(value) =>
                                        updateAlternativeTechnology(
                                          index,
                                          'substance_from',
                                          value,
                                        )
                                      }
                                    />
                                    <FieldErrorIndicator
                                      errors={
                                        alternativeTechnologiesErrors?.[index]
                                      }
                                      field="substance_from"
                                    />
                                  </div>
                                </div>
                                <div className="flex flex-col">
                                  <div
                                    className={cx({ 'md:hidden': index !== 0 })}
                                  >
                                    <Label
                                      htmlFor={`substance-to-${editingProject.id}-${index}`}
                                    >
                                      Substance converted to
                                    </Label>
                                  </div>
                                  <div className="flex items-center">
                                    <SubstanceSelect
                                      id={`substance-to-${editingProject.id}-${index}`}
                                      options={substanceOptions}
                                      value={entry.substance_to}
                                      onChange={(value) =>
                                        updateAlternativeTechnology(
                                          index,
                                          'substance_to',
                                          value,
                                        )
                                      }
                                    />
                                    <FieldErrorIndicator
                                      errors={
                                        alternativeTechnologiesErrors?.[index]
                                      }
                                      field="substance_to"
                                    />
                                  </div>
                                </div>
                                <IconButton
                                  aria-label="Remove alternative technology"
                                  className="justify-self-start"
                                  onClick={() => {
                                    updateSummaryData((projectData) => ({
                                      ...projectData,
                                      alternative_technologies:
                                        projectData.alternative_technologies.filter(
                                          (_, entryIndex) =>
                                            entryIndex !== index,
                                        ),
                                    }))

                                    updateErrors(
                                      'alternative_technologies',
                                      index,
                                    )
                                  }}
                                >
                                  <IoTrash
                                    className="fill-gray-400"
                                    size={18}
                                  />
                                </IconButton>
                              </div>
                            ),
                          )}
                        </div>
                        <SubmitButton
                          title="Add alternative technology"
                          onSubmit={() =>
                            updateSummaryData((projectData) => ({
                              ...projectData,
                              alternative_technologies: [
                                ...projectData.alternative_technologies,
                                createAlternativeTechnology(),
                              ],
                            }))
                          }
                          className="mr-auto mt-4 min-h-8"
                        />
                      </div>
                    </>
                  )}
                </div>
              )}

              {currentTab === 2 && (
                <div>
                  {getTabErrors('enterprises').length > 0 && (
                    <ErrorsList errors={getTabErrors('enterprises')} />
                  )}
                  {SectionApplicable('enterprises_not_applicable')}
                  {!summaryData.enterprises_not_applicable && (
                    <>
                      <Divider className="my-5" />
                      <div className="flex flex-col">
                        <div className="flex flex-col gap-y-4">
                          {summaryData.enterprises.map((entry, index) => (
                            <div
                              key={index}
                              className="grid max-w-5xl grid-cols-1 items-start gap-4 md:grid-cols-[16rem_minmax(0,36rem)_auto]"
                            >
                              {index > 0 && (
                                <Divider className="col-span-full md:hidden" />
                              )}
                              <div className="flex flex-col">
                                <div
                                  className={cx({ 'md:hidden': index !== 0 })}
                                >
                                  <Label
                                    htmlFor={`enterprise-name-${editingProject.id}-${index}`}
                                  >
                                    Name of enterprise
                                  </Label>
                                </div>
                                <div className="flex items-center">
                                  <div className="w-full min-w-0">
                                    <SimpleInput
                                      id={`enterprise-name-${editingProject.id}-${index}`}
                                      label=""
                                      type="text"
                                      value={entry.name}
                                      onChange={(
                                        event: ChangeEvent<HTMLInputElement>,
                                      ) =>
                                        updateEnterprise(
                                          index,
                                          'name',
                                          event.target.value,
                                        )
                                      }
                                    />
                                  </div>
                                  <div className="w-7 shrink-0">
                                    <FieldErrorIndicator
                                      errors={enterprisesErrors?.[index]}
                                      field="name"
                                    />
                                  </div>
                                </div>
                              </div>
                              <div className="flex flex-col">
                                <div
                                  className={cx({ 'md:hidden': index !== 0 })}
                                >
                                  <Label
                                    htmlFor={`enterprise-address-${editingProject.id}-${index}`}
                                  >
                                    Address of enterprise
                                  </Label>
                                </div>
                                <div className="flex items-center">
                                  <div className="w-full min-w-0">
                                    <TextareaAutosize
                                      id={`enterprise-address-${editingProject.id}-${index}`}
                                      className={`${textAreaClassname} min-h-24 w-full pb-2`}
                                      minRows={3}
                                      style={STYLE}
                                      value={entry.address}
                                      onChange={(
                                        event: ChangeEvent<HTMLTextAreaElement>,
                                      ) =>
                                        updateEnterprise(
                                          index,
                                          'address',
                                          event.target.value,
                                        )
                                      }
                                    />
                                  </div>
                                  <div className="w-7 shrink-0">
                                    <FieldErrorIndicator
                                      errors={enterprisesErrors?.[index]}
                                      field="address"
                                    />
                                  </div>
                                </div>
                              </div>
                              <IconButton
                                aria-label="Remove enterprise"
                                className="self-end justify-self-start md:mb-7"
                                onClick={() => {
                                  updateSummaryData((projectData) => ({
                                    ...projectData,
                                    enterprises: projectData.enterprises.filter(
                                      (_, entryIndex) => entryIndex !== index,
                                    ),
                                  }))

                                  updateErrors('enterprises', index)
                                }}
                              >
                                <IoTrash className="fill-gray-400" size={18} />
                              </IconButton>
                            </div>
                          ))}
                        </div>
                        <SubmitButton
                          title="Add enterprise"
                          onSubmit={() =>
                            updateSummaryData((projectData) => ({
                              ...projectData,
                              enterprises: [
                                ...projectData.enterprises,
                                createEnterprise(),
                              ],
                            }))
                          }
                          className="mr-auto mt-4 h-8"
                        />
                      </div>
                    </>
                  )}
                </div>
              )}

              {currentTab === 3 && (
                <div>
                  {getTabErrors('equipments').length > 0 && (
                    <ErrorsList errors={getTabErrors('equipments')} />
                  )}
                  {SectionApplicable('equipments_not_applicable')}
                  {!summaryData.equipments_not_applicable && (
                    <>
                      <Divider className="my-5" />
                      <div className="flex flex-col">
                        <SubSectionTitle className="!mb-3">
                          Fate of ODS-BASED PRODUCTION EQUIPMENT - List of
                          equipment rendered unusable (baseline)
                        </SubSectionTitle>
                        <div className="flex flex-col gap-y-4">
                          {summaryData.equipments.map((entry, index) => (
                            <div
                              key={index}
                              className="grid max-w-[84rem] grid-cols-1 items-start gap-4 md:grid-cols-2 xl:grid-cols-[16rem_22rem_16rem_14rem_auto]"
                            >
                              {index > 0 && (
                                <Divider className="col-span-full xl:hidden" />
                              )}
                              <div className="w-full">
                                <div
                                  className={cx({ 'xl:hidden': index !== 0 })}
                                >
                                  <Label
                                    htmlFor={`equipment-name-${editingProject.id}-${index}`}
                                  >
                                    Name of equipment
                                  </Label>
                                </div>
                                <div className="flex items-center">
                                  <div className="w-full">
                                    <SimpleInput
                                      id={`equipment-name-${editingProject.id}-${index}`}
                                      label=""
                                      type="text"
                                      value={entry.name}
                                      onChange={(
                                        event: ChangeEvent<HTMLInputElement>,
                                      ) =>
                                        updateEquipment(
                                          index,
                                          'name',
                                          event.target.value,
                                        )
                                      }
                                    />
                                  </div>
                                  <div className="w-7 shrink-0">
                                    <FieldErrorIndicator
                                      errors={equipmentsErrors?.[index]}
                                      field="name"
                                    />
                                  </div>
                                </div>
                              </div>
                              <div className="w-full">
                                <div
                                  className={cx({ 'xl:hidden': index !== 0 })}
                                >
                                  <Label
                                    htmlFor={`equipment-description-${editingProject.id}-${index}`}
                                  >
                                    Description
                                  </Label>
                                </div>
                                <div className="flex items-center">
                                  <TextareaAutosize
                                    id={`equipment-description-${editingProject.id}-${index}`}
                                    className={`${textAreaClassname} min-h-10 w-full pb-2`}
                                    minRows={1}
                                    style={STYLE}
                                    value={entry.description}
                                    onChange={(
                                      event: ChangeEvent<HTMLTextAreaElement>,
                                    ) =>
                                      updateEquipment(
                                        index,
                                        'description',
                                        event.target.value,
                                      )
                                    }
                                  />
                                  <div className="w-7 shrink-0">
                                    <FieldErrorIndicator
                                      errors={equipmentsErrors?.[index]}
                                      field="description"
                                    />
                                  </div>
                                </div>
                              </div>
                              <DisposalTypeSelect
                                id={`equipment-disposal_type-${editingProject.id}-${index}`}
                                label="Disposal type"
                                labelClassName={cx({
                                  'xl:hidden': index !== 0,
                                })}
                                options={disposalTypeOptions}
                                value={entry.disposal_type}
                                onChange={(value) =>
                                  updateEquipment(index, 'disposal_type', value)
                                }
                                errors={equipmentsErrors?.[index]}
                              />
                              <div className="w-full">
                                <div
                                  className={cx({ 'xl:hidden': index !== 0 })}
                                >
                                  <Label
                                    htmlFor={`equipment-disposal_date-${editingProject.id}-${index}`}
                                  >
                                    Date of disposal
                                  </Label>
                                </div>
                                <div className="flex items-center">
                                  <DateInput
                                    id={`equipment-disposal_date-${editingProject.id}-${index}`}
                                    className="!m-0 w-full flex-1"
                                    value={entry.disposal_date}
                                    formatValue={(value) =>
                                      dayjs(value).format('DD/MM/YYYY')
                                    }
                                    onChange={(event) =>
                                      updateEquipment(
                                        index,
                                        'disposal_date',
                                        event.target.value,
                                      )
                                    }
                                  />
                                  <div className="w-7 shrink-0">
                                    <FieldErrorIndicator
                                      errors={equipmentsErrors?.[index]}
                                      field="disposal_date"
                                    />
                                  </div>
                                </div>
                              </div>
                              <IconButton
                                aria-label="Remove equipment"
                                className="justify-self-start xl:self-end"
                                onClick={() => {
                                  updateSummaryData((projectData) => ({
                                    ...projectData,
                                    equipments: projectData.equipments.filter(
                                      (_, entryIndex) => entryIndex !== index,
                                    ),
                                  }))

                                  updateErrors('equipments', index)
                                }}
                              >
                                <IoTrash className="fill-gray-400" size={18} />
                              </IconButton>
                            </div>
                          ))}
                        </div>
                        <SubmitButton
                          title="Add equipment"
                          onSubmit={() =>
                            updateSummaryData((projectData) => ({
                              ...projectData,
                              equipments: [
                                ...projectData.equipments,
                                createEquipment(),
                              ],
                            }))
                          }
                          className="mr-auto mt-4 h-8"
                        />
                      </div>
                    </>
                  )}
                </div>
              )}
            </div>
          </DialogContent>
          <DialogActions className="px-6 py-3">
            {isSaving && (
              <CircularProgress
                color="inherit"
                size="30px"
                className="mr-2 text-white"
              />
            )}
            <SubmitButton
              title="Cancel"
              onSubmit={closeDialog}
              isDisabled={isSaving}
              className={
                isSaving
                  ? disabledButtonClassname
                  : '!border-white bg-white !text-primary hover:border-white hover:bg-white hover:text-primary'
              }
            />
            <SubmitButton
              title="Done"
              onSubmit={saveSummaryData}
              isDisabled={isSaving}
              className={
                isSaving
                  ? disabledButtonClassname
                  : 'hover:border-secondary hover:bg-secondary hover:text-white'
              }
            />
          </DialogActions>
        </Dialog>
      )}
    </div>
  )
}

export default PCRSummaryOfKeyData
