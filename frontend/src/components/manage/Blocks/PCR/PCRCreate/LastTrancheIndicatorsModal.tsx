import Link from '@ors/components/ui/Link/Link'
import { PCRLastTrancheErrorType } from '../interfaces'

import { Modal, Box, Typography, Button, Divider } from '@mui/material'
import { FaExternalLinkAlt } from 'react-icons/fa'
import { map } from 'lodash'

const LastTrancheIndicatorsModal = ({
  lastTrancheError,
  onClose,
  closeLabel = 'Cancel',
}: {
  lastTrancheError: PCRLastTrancheErrorType
  onClose: () => void
  closeLabel?: string
}) => (
  <Modal
    aria-labelledby="last-tranche-indicators-modal"
    open={true}
    onClose={onClose}
    keepMounted
  >
    <Box className="flex w-full max-w-[90%] flex-col gap-4 absolute-center sm:max-w-lg lg:max-w-3xl">
      <Typography className="text-[20px] font-medium text-black">
        Raise a PCR
      </Typography>
      <Typography className="text-lg text-primary">
        {lastTrancheError.error} Find the last tranche here:
      </Typography>
      <div className="mt-3 flex max-h-[50vh] flex-col overflow-y-auto">
        {map(lastTrancheError.last_tranche_projects, (project, index) => (
          <div key={project.id}>
            <Link
              component="a"
              className="flex w-fit gap-2 text-lg normal-case leading-tight !text-inherit no-underline"
              href={`/projects-listing/${project.id}/impact`}
              target="_blank"
              rel="noopener noreferrer nofollow"
            >
              <FaExternalLinkAlt
                size={16}
                className="min-h-[16px] min-w-[16px]"
              />
              <span>
                {project.title}
                {!!project.tranche && (
                  <span className="font-medium">
                    {' '}
                    (tranche {project.tranche})
                  </span>
                )}{' '}
                <span className="italic">[{project.code ?? 'N/A'}]</span>
              </span>
            </Link>
            {index !== lastTrancheError.last_tranche_projects.length - 1 && (
              <Divider className="my-3" />
            )}
          </div>
        ))}
      </div>
      <div className="flex justify-end">
        <Button
          className="h-10 border border-solid border-[#F2F2F2] bg-[#F2F2F2] text-base leading-none text-[#4D4D4D] hover:border-primary hover:bg-[#F2F2F2] hover:text-[#4D4D4D]"
          onClick={onClose}
        >
          {closeLabel}
        </Button>
      </div>
    </Box>
  </Modal>
)

export default LastTrancheIndicatorsModal
