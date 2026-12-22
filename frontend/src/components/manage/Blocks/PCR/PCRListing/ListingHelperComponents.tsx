import Field from '@ors/components/manage/Form/Field'
import { getFilterOptions } from '@ors/components/manage/Utils/utilFunctions'
import { pcrStatusColors } from './listingConstants'
import { pcrFieldsMapping } from '../constants'
import { getFilterKey } from './listingUtils'
import {
  PCRViewToggleProps,
  PCRViewType,
  PCRSelectFilterProps,
} from './listingInterfaces'

import { ToggleButtonGroup, ToggleButton } from '@mui/material'
import { IoChevronDown, IoEllipse } from 'react-icons/io5'
import { map, union } from 'lodash'
import cx from 'classnames'

export const PCRViewToggle = <T extends PCRViewType>({
  ariaLabel,
  value,
  options,
  onChange,
}: PCRViewToggleProps<T>) => (
  <ToggleButtonGroup
    aria-label={ariaLabel}
    exclusive
    value={value}
    onChange={(_, newValue: T | null) => {
      if (newValue) {
        onChange(newValue)
      }
    }}
  >
    {map(options, ({ id, label }) => (
      <ToggleButton
        key={id}
        value={id}
        className="h-9 whitespace-nowrap rounded-none border-primary bg-white px-4 text-base normal-case tracking-wide text-primary first:rounded-l-lg last:rounded-r-lg"
        classes={{ selected: '!bg-primary !text-mlfs-hlYellow' }}
      >
        {label}
      </ToggleButton>
    ))}
  </ToggleButtonGroup>
)

export const PCRStatusLegend = () => (
  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pb-2">
    {map(pcrStatusColors, (color, status) => (
      <div key={status} className="flex items-center gap-1.5">
        <IoEllipse color={color} size={12} />
        <span>{status}</span>
      </div>
    ))}
  </div>
)

const filtersDefaultProps = {
  multiple: true,
  value: [],
  popupIcon: <IoChevronDown size="18" color="#2F2F38" />,
  componentsProps: { popupIndicator: { sx: { transform: 'none !important' } } },
  getOptionLabel: (option: any) => option?.name,
}

export const SelectFilter = ({
  field,
  filters,
  optionsByField,
  filtersByValue,
  handleFilterChange,
  handleParamsChange,
}: PCRSelectFilterProps) => {
  const filterField = getFilterKey(field, filtersByValue)
  const width = field === 'pcr_submission_year' ? 'w-[11rem]' : 'w-[8.5rem]'

  return (
    <Field
      widget="autocomplete"
      Input={{ placeholder: pcrFieldsMapping[field] }}
      options={getFilterOptions(filters, optionsByField[field], filterField)}
      onChange={(_, value) => {
        const selectedValue = filters[filterField] || []
        const newValue = union(selectedValue, value)

        handleFilterChange({ [filterField]: newValue })
        handleParamsChange({
          [filterField]: map(newValue, 'id').join(','),
          offset: 0,
        })
      }}
      {...filtersDefaultProps}
      FieldProps={{ className: cx('mb-0', width, 'BPList') }}
    />
  )
}
