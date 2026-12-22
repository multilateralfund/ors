import DateRangePicker from '@ors/components/ui/DateRangePicker/DateRangePicker'
import { SearchFilter } from '@ors/components/manage/Blocks/ProjectsListing/HelperComponents'
import { SelectFilter } from './ListingHelperComponents'
import { listingFiltersByValue } from './listingConstants'
import { PCRViewType } from './listingInterfaces'
import { PCRFiltersProps } from '../interfaces'

const PCRFilters = ({
  view,
  form,
  filters,
  optionsByField,
  handleFilterChange,
  handleParamsChange,
}: PCRFiltersProps & { view: PCRViewType }) => {
  const filterProps = {
    filters,
    optionsByField,
    filtersByValue: listingFiltersByValue,
    handleFilterChange,
    handleParamsChange,
  }

  const handleDateRangeChange = (start: string, end: string) => {
    const dates = {
      pcr_submission_date_after: start,
      pcr_submission_date_before: end,
    }

    handleFilterChange(dates)
    handleParamsChange({ ...dates, offset: 0 })
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <form ref={form} onSubmit={(e) => e.preventDefault()}>
        <SearchFilter
          placeholder="Search by keyword..."
          {...{ form, filters, handleFilterChange, handleParamsChange }}
        />
      </form>
      <SelectFilter field="status" {...filterProps} />
      {view !== 'projects' && (
        <SelectFilter field="pcr_status" {...filterProps} />
      )}
      <SelectFilter field="country" {...filterProps} />
      <SelectFilter field="lead_agency" {...filterProps} />
      <SelectFilter field="cluster" {...filterProps} />
      <SelectFilter field="project_type" {...filterProps} />
      <SelectFilter field="sector" {...filterProps} />
      <SelectFilter field="category" {...filterProps} />
      {view === 'projects' ? (
        <>
          <SelectFilter field="pcr_due" {...filterProps} />
          <SelectFilter field="ad_hoc_pcr" {...filterProps} />
        </>
      ) : (
        <>
          <SelectFilter field="pcr_submission_year" {...filterProps} />
          <DateRangePicker
            label="PCR submission date"
            start={filters.pcr_submission_date_after || ''}
            end={filters.pcr_submission_date_before || ''}
            onChange={handleDateRangeChange}
          />
        </>
      )}
    </div>
  )
}

export default PCRFilters
