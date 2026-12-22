import {
  displaySearchTerm,
  displaySelectedOption,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import {
  formatEntity,
  getAreFiltersApplied,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import { pcrFieldsMapping, initialFilters, initialParams } from '../constants'
import { getFilterKey, getPcrHiddenFilters } from './listingUtils'
import { PCRViewType } from './listingInterfaces'
import { PCRFiltersProps } from '../interfaces'
import {
  listingSelectedOptsFields,
  listingFiltersWithLabel,
  listingFiltersByValue,
} from './listingConstants'

import { filter, map, omit } from 'lodash'
import { Typography } from '@mui/material'
import { IoClose } from 'react-icons/io5'
import dayjs from 'dayjs'

const PCRFiltersSelectedOpts = ({
  view,
  form,
  filters,
  optionsByField,
  handleFilterChange,
  handleParamsChange,
}: PCRFiltersProps & { view: PCRViewType }) => {
  const hiddenFilters = getPcrHiddenFilters(view)
  const visibleFilters: Record<string, any> = omit(filters, hiddenFilters)

  const areFiltersApplied = !!(
    getAreFiltersApplied(visibleFilters) ||
    visibleFilters.search ||
    visibleFilters.pcr_submission_date_after ||
    visibleFilters.pcr_submission_date_before
  )

  const getEntities = (field: string, entityIdentifier: string) =>
    formatEntity([
      ...(filters[entityIdentifier] ?? []),
      ...(optionsByField[field] ?? []),
    ])

  const visibleFields = filter(
    listingSelectedOptsFields,
    (field) => !hiddenFilters.includes(field),
  )

  const filterSelectedOpts = map(visibleFields, (field) => {
    const entityIdentifier = getFilterKey(field, listingFiltersByValue)

    return {
      entities: getEntities(field, entityIdentifier),
      entityIdentifier,
      extraLabel: listingFiltersWithLabel.includes(field)
        ? pcrFieldsMapping[field]
        : undefined,
    }
  })

  const displaySelectedDate = (label: string, field: string) =>
    !!visibleFilters[field] && (
      <Typography
        className="inline-flex items-center gap-2 rounded-lg bg-gray-200 px-2 py-1 text-lg font-normal text-black theme-dark:bg-gray-700/20"
        component="p"
        variant="h6"
      >
        {label}: {dayjs(visibleFilters[field]).format('D MMM YYYY')}
        <IoClose
          className="cursor-pointer"
          color="#666"
          size={18}
          onClick={() => {
            handleFilterChange({ [field]: '' })
            handleParamsChange({ [field]: '', offset: 0 })
          }}
        />
      </Typography>
    )

  return (
    areFiltersApplied && (
      <div className="mt-1.5 flex flex-wrap gap-2">
        {displaySearchTerm(
          form,
          filters,
          handleFilterChange,
          handleParamsChange,
        )}
        {map(filterSelectedOpts, (selectedOpt) =>
          displaySelectedOption(
            filters,
            selectedOpt.entities,
            selectedOpt.entityIdentifier,
            handleFilterChange,
            handleParamsChange,
            'id',
            selectedOpt.extraLabel,
          ),
        )}
        {displaySelectedDate(
          'PCR submission from',
          'pcr_submission_date_after',
        )}
        {displaySelectedDate('PCR submission to', 'pcr_submission_date_before')}
        <Typography
          className="cursor-pointer content-center text-lg font-medium"
          component="span"
          color="secondary"
          onClick={() => {
            const inputSearch = form.current?.search
            if (inputSearch) {
              inputSearch.value = ''
            }
            handleFilterChange({ ...initialFilters, ...initialParams })
            handleParamsChange({ ...initialParams, offset: 0 })
          }}
        >
          Clear All
        </Typography>
      </div>
    )
  )
}

export default PCRFiltersSelectedOpts
