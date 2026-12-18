import { useContext } from 'react'

import PCRArchiveWrapper from '@ors/components/manage/Blocks/PCR/PCRArchive/PCRArchiveWrapper'
import PageWrapper from '@ors/components/theme/PageWrapper/PageWrapper'
import PermissionsContext from '@ors/contexts/PermissionsContext'
import usePageTitle from '@ors/hooks/usePageTitle'

import { Redirect } from 'wouter'

export default function PCRArchivePage() {
  usePageTitle('Legacy PCR view')

  const { canViewPCR } = useContext(PermissionsContext)

  if (!canViewPCR) {
    return <Redirect to="/projects-listing/listing" />
  }

  return (
    <PageWrapper>
      <PCRArchiveWrapper />
    </PageWrapper>
  )
}
