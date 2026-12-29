import {
  displaySearchTerm,
  displaySelectedOption,
} from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import {
  formatEntity,
  getAreFiltersApplied,
} from '@ors/components/manage/Blocks/ProjectsListing/utils'
import { getFilterKey } from '../PCRListing/listingUtils'
import { PCRFiltersProps } from '../interfaces'
import { initialFilters } from '../constants'
import {
  initialParams,
  selectedOptsFields,
  filtersByValue,
} from './manageConstants'

import { Typography } from '@mui/material'
import { map } from 'lodash'

const ManagePCRsFiltersSelectedOpts = ({
  form,
  filters,
  optionsByField,
  handleFilterChange,
  handleParamsChange,
}: PCRFiltersProps) => {
  const areFiltersApplied = filters.search || getAreFiltersApplied(filters)

  return (
    areFiltersApplied && (
      <div className="mt-1.5 flex flex-wrap gap-2">
        {displaySearchTerm(
          form,
          filters,
          handleFilterChange,
          handleParamsChange,
        )}
        {map(selectedOptsFields, (field) =>
          displaySelectedOption(
            filters,
            formatEntity(optionsByField[field]),
            getFilterKey(field, filtersByValue),
            handleFilterChange,
            handleParamsChange,
          ),
        )}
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

export default ManagePCRsFiltersSelectedOpts
