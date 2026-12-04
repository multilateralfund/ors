import { pcrStatusColors } from '../constants'

import { IoEllipse } from 'react-icons/io5'
import { map } from 'lodash'

const PCRStatusLegend = () => (
  <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
    {map(pcrStatusColors, (color, status) => (
      <div key={status} className="flex items-center gap-1.5">
        <IoEllipse color={color} size={12} />
        <span>{status}</span>
      </div>
    ))}
  </div>
)

export default PCRStatusLegend
