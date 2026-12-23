import { SearchFilter } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { SelectFilter } from '../PCRListing/ListingHelperComponents'
import { managePcrsFiltersByValue } from '../constants'
import { PCRFiltersProps } from '../interfaces'

const ManagePCRsFilters = ({
  form,
  filters,
  optionsByField,
  handleFilterChange,
  handleParamsChange,
}: PCRFiltersProps) => {
  const filterProps = {
    filters,
    optionsByField,
    filtersByValue: managePcrsFiltersByValue,
    handleFilterChange,
    handleParamsChange,
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <form ref={form} onSubmit={(e) => e.preventDefault()}>
        <SearchFilter
          placeholder="Search by keyword..."
          {...{ form, filters, handleFilterChange, handleParamsChange }}
        />
      </form>
      <SelectFilter field="region" {...filterProps} />
      <SelectFilter field="country" {...filterProps} />
      <SelectFilter field="lead_agency" {...filterProps} />
      <SelectFilter field="cluster" {...filterProps} />
      <SelectFilter field="category" {...filterProps} />
      <SelectFilter field="completed_only" {...filterProps} />
    </div>
  )
}

export default ManagePCRsFilters
