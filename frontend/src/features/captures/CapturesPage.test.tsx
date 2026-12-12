import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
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
            name: 'grey graphic T-shirt',
            description: 'Light grey tee with red lettering',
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
  expect(screen.getByText('Light grey tee with red lettering')).toBeInTheDocument()
  expect(screen.getByText('0:04')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: 'grey graphic T-shirt' })).toHaveAttribute(
    'src',
    'data:image/jpeg;base64,abc',
  )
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

it('shows an error when the backend fails', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json({ detail: 'The tagging model call failed' }, { status: 502 })),
  )
  renderPage()

  await uploadAndAnalyse()

  expect(await screen.findByRole('alert')).toBeInTheDocument()
})
