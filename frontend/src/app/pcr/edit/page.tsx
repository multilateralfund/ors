import { useContext } from 'react'

import PCREditWrapper from '@ors/components/manage/Blocks/PCR/PCREdit/PCREditWrapper'
import PageWrapper from '@ors/components/theme/PageWrapper/PageWrapper'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import usePageTitle from '@ors/hooks/usePageTitle'

import { Redirect } from 'wouter'

export default function PCREdit() {
  usePageTitle('PCR edit')

  const { canEditPCR } = useContext(PermissionsContext)

  if (!canEditPCR) {
    return <Redirect to="/pcr" />
  }

  return (
    <PageWrapper>
      <PCREditWrapper />
    </PageWrapper>
  )
}
