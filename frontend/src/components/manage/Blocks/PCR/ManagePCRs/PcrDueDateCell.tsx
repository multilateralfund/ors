import { useEffect, useRef, useState, FocusEvent } from 'react'

import { TypeableDateInput } from '@ors/components/manage/Blocks/Replenishment/Inputs'
import { formatDate } from '../utils'

import { ICellRendererParams } from 'ag-grid-community'
import { IoClose } from 'react-icons/io5'
import cx from 'classnames'
import dayjs from 'dayjs'

type PcrDueDateCellProps = ICellRendererParams & {
  unmarkProjects: (ids: number[]) => void
  updatePcrDueDate: (id: number, date: string) => void
}

const PcrDueDateCell = ({
  data,
  node,
  unmarkProjects,
  updatePcrDueDate,
}: PcrDueDateCellProps) => {
  const containerRef = useRef<HTMLDivElement>(null)
  const inputId = `pcr_due_date_${data.id}`

  const savedDate = data.pcr_due_date ?? ''

  const [date, setDate] = useState(savedDate)
  const [isEditing, setIsEditing] = useState(false)

  const isDateOverdue = dayjs(date).isBefore(dayjs(), 'day')

  useEffect(() => {
    setDate(savedDate)
  }, [savedDate])

  useEffect(() => {
    if (isEditing) {
      containerRef.current
        ?.querySelector<HTMLInputElement>(`#${inputId}_text`)
        ?.focus()
    }
  }, [inputId, isEditing])

  const onBlur = (event: FocusEvent<HTMLDivElement>) => {
    if (
      !isEditing ||
      event.target.dataset.display !== undefined ||
      event.currentTarget.contains(event.relatedTarget)
    ) {
      return
    }

    setIsEditing(false)

    if (!date) {
      setDate(savedDate)
    } else if (date !== savedDate) {
      node.setData({ ...data, pcr_due_date: date })
      updatePcrDueDate(data.id, date)
    }
  }

  return (
    <div
      ref={containerRef}
      className={cx(
        'relative flex w-full items-center justify-center px-12 py-2',
        { 'cursor-pointer': !isEditing },
      )}
      onClick={() => setIsEditing(true)}
      onBlur={onBlur}
    >
      {isEditing ? (
        <div className="w-36">
          <TypeableDateInput
            id={inputId}
            className={cx('!ml-0 h-8 w-36', { '!text-red-500': isDateOverdue })}
            value={date}
            onChange={(event) => setDate(event.target.value)}
            onKeyDown={(event) =>
              event.key === 'Enter' && event.currentTarget.blur()
            }
          />
        </div>
      ) : (
        <span
          className={cx('min-w-0 truncate', { 'text-red-500': isDateOverdue })}
          data-display
          tabIndex={0}
          onFocus={() => setIsEditing(true)}
        >
          {formatDate(date) || '-'}
        </span>
      )}
      <IoClose
        className="absolute right-2 min-h-6 min-w-6 cursor-pointer fill-gray-600"
        size={24}
        onClick={(event) => {
          event.stopPropagation()
          unmarkProjects([data.id])
        }}
      />
    </div>
  )
}

export default PcrDueDateCell
