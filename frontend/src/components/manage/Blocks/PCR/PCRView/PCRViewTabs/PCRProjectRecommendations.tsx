import { useContext } from 'react'

import PCRDataContext from '@ors/contexts/PCR/PCRDataContext'
import {
  SubSectionTitle,
  NrEntity,
  NoDataReported,
  detailItem,
} from './ViewHelperComponents'
import { PCRResponse } from '../../interfaces'
import {
  pcrFieldsMapping,
  textareaClassname,
  borderedContainerClassname,
} from '../../constants'

import { MdOutlineLightbulb } from 'react-icons/md'
import { filter, map } from 'lodash'
import { Divider } from '@mui/material'
import cx from 'classnames'

const PCRProjectRecommendations = ({ crtTab }: { crtTab: number }) => {
  const { pcr: pcrData, agencyIds } = useContext(PCRDataContext)
  const pcr = pcrData.data as PCRResponse
  const crtAgencyId = agencyIds[crtTab]

  const prData = filter(
    pcr.future_project_recommendations,
    ({ agency_id }) => agency_id === crtAgencyId,
  )

  return (
    <div className={cx('bg-white px-6 py-4', borderedContainerClassname)}>
      <div className="mb-5 flex items-start gap-2">
        <MdOutlineLightbulb size={22} className="mt-0.5 shrink-0" />
        <SubSectionTitle>Recommendations for future projects</SubSectionTitle>
      </div>
      {prData.length > 0 ? (
        map(prData, (pr, prIndex) => (
          <div key={prIndex}>
            <div className="mb-1 ml-9 text-[#4D4D4D]">
              {pcrFieldsMapping.title}
            </div>
            <div className="flex gap-3">
              {NrEntity(prIndex)}
              <div className="flex min-w-0 flex-1 flex-col gap-3">
                <h4 className="m-0 w-full text-lg font-semibold text-primary lg:w-[65%]">
                  {pr.title || '-'}
                </h4>
                {detailItem(
                  pcrFieldsMapping.description,
                  pr.description,
                  textareaClassname,
                )}
              </div>
            </div>
            {prIndex !== prData.length - 1 && <Divider className="my-4" />}
          </div>
        ))
      ) : (
        <NoDataReported text="No data reported." />
      )}
    </div>
  )
}

export default PCRProjectRecommendations
