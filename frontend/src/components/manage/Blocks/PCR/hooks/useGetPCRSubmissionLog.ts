import { PCRSubmissionLogItem } from '../interfaces'
import { getResults } from '@ors/helpers'
import useApi from '@ors/hooks/useApi'

export function useGetPCRSubmissionLog(params: Record<string, any>) {
  const { data, ...rest } = useApi<{
    count: number
    results: PCRSubmissionLogItem[]
  }>({
    options: {
      params,
      triggerIf: false,
      withStoreCache: false,
    },
    path: 'api/pcr-metaprojects/submission_log/',
  })

  const logResults = getResults<PCRSubmissionLogItem>(data)

  return { ...rest, data, ...logResults }
}
