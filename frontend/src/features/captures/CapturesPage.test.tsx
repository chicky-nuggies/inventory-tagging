import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { CapturesPage } from './CapturesPage'

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  render(
    <QueryClientProvider client={client}>
      <CapturesPage />
    </QueryClientProvider>,
  )
}

async function uploadAndAnalyse() {
  const user = userEvent.setup()
  const file = new File(['video bytes'], 'clip.mp4', { type: 'video/mp4' })
  await user.upload(screen.getByLabelText('Video'), file)
  await user.click(screen.getByRole('button', { name: /analyse video/i }))
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('shows a card for each item in the response', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({
        items: [
          {
            id: 7,
            name: 'grey graphic T-shirt',
            description: 'Light grey tee with red lettering',
            category: 'top',
            seconds: 4,
            image: 'data:image/jpeg;base64,abc',
          },
        ],
      }),
    ),
  )
  renderPage()

  await uploadAndAnalyse()

  expect(await screen.findByText('grey graphic T-shirt')).toBeInTheDocument()
  expect(screen.getByText('top')).toBeInTheDocument()
  expect(screen.getByText('Light grey tee with red lettering')).toBeInTheDocument()
  expect(screen.getByText('0:04')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: 'Light grey tee with red lettering' })).toHaveAttribute(
    'src',
    'data:image/jpeg;base64,abc',
  )
  expect(screen.getByText('Best frame at 0:04')).toBeInTheDocument()
})

it('shows the server detail for a 422 instead of a generic retry message', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({ detail: 'Video is longer than 120 seconds' }, { status: 422 }),
    ),
  )
  renderPage()

  await uploadAndAnalyse()

  expect(await screen.findByText('Video is longer than 120 seconds')).toBeInTheDocument()
})

it('warns and blocks analysis when the selected clip is over 120 seconds', async () => {
  renderPage()
  const user = userEvent.setup()
  const file = new File(['video bytes'], 'long-clip.mp4', { type: 'video/mp4' })
  await user.upload(screen.getByLabelText('Video'), file)

  expect(screen.getByText('long-clip.mp4')).toBeInTheDocument()
  const probe = document.querySelector('video')
  expect(probe).not.toBeNull()
  Object.defineProperty(probe, 'duration', { value: 150, configurable: true })
  fireEvent.loadedMetadata(probe as Element)

  expect(await screen.findByRole('alert')).toHaveTextContent(/over 2:00/)
  expect(screen.getByRole('button', { name: /analyse video/i })).toBeDisabled()
})

it('shows the item count, copies the list and resets for another video', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json({
        items: [
          {
            id: 7,
            name: 'grey graphic T-shirt',
            description: 'Light grey tee with red lettering',
            category: 'top',
            seconds: 4,
            image: 'data:image/jpeg;base64,abc',
          },
        ],
      }),
    ),
  )
  const writeText = vi.fn(async () => {})
  renderPage()

  await uploadAndAnalyse()

  expect(await screen.findByText('1 item found in this video')).toBeInTheDocument()
  const user = userEvent.setup()
  // userEvent.setup() installs its own clipboard stub, so stub after it.
  Object.defineProperty(window.navigator, 'clipboard', {
    value: { writeText },
    configurable: true,
  })
  await user.click(screen.getByRole('button', { name: /copy item list/i }))
  expect(writeText).toHaveBeenCalledWith(
    expect.stringContaining(
      'grey graphic T-shirt — Light grey tee with red lettering (best frame at 0:04)',
    ),
  )
  expect(await screen.findByRole('button', { name: /copied/i })).toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: /analyse another video/i }))
  expect(screen.queryByText('grey graphic T-shirt')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: /analyse video/i })).toBeDisabled()
})

it('shows an error when the backend fails', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json({ detail: 'The tagging model call failed' }, { status: 502 })),
  )
  renderPage()

  await uploadAndAnalyse()

  expect(await screen.findByRole('alert')).toBeInTheDocument()
})
