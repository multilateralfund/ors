import Link from '@ors/components/ui/Link/Link'
import { PCRLastTrancheType } from '../interfaces'

import { Modal, Box, Typography, Button, Divider } from '@mui/material'
import { FaExternalLinkAlt } from 'react-icons/fa'
import { map } from 'lodash'

const LastTrancheIndicatorsModal = ({
  title,
  message,
  projects,
  onClose,
  onContinue,
  question,
  continueLabel = 'Continue',
  closeLabel = 'Close',
}: {
  title: string
  message: string
  projects: PCRLastTrancheType[]
  onClose: () => void
  onContinue?: () => void
  question?: string
  continueLabel?: string
  closeLabel?: string
}) => (
  <Modal
    aria-labelledby="last-tranche-indicators-modal"
    open={true}
    onClose={onContinue ?? onClose}
    keepMounted
  >
    <Box className="flex w-full max-w-[90%] flex-col gap-4 absolute-center sm:max-w-lg lg:max-w-3xl">
      <Typography
        id="last-tranche-indicators-modal"
        className="text-[20px] font-medium text-black"
      >
        {title}
      </Typography>
      <Typography className="text-lg text-primary">
        {message} Find the last tranche here:
      </Typography>
      <div className="mt-3 flex max-h-[50vh] flex-col overflow-y-auto">
        {map(projects, (project, index) => (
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
            {index !== projects.length - 1 && <Divider className="my-3" />}
          </div>
        ))}
      </div>
      {question && (
        <Typography className="mt-3 text-lg font-medium text-black">
          {question}
        </Typography>
      )}
      <div className="flex flex-wrap justify-end gap-3">
        {onContinue && (
          <Button
            className="h-10 text-base leading-none"
            onClick={onContinue}
            variant="contained"
            color="secondary"
          >
            {continueLabel}
          </Button>
        )}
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
