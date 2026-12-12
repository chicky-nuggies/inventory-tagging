import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { HealthStatus } from './HealthStatus'

function renderStatus() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <HealthStatus />
    </QueryClientProvider>,
  )
}

afterEach(() => vi.unstubAllGlobals())

it('shows the backend status', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json({ status: 'ok' })),
  )
  renderStatus()
  expect(await screen.findByText(/Backend reachable · ok/)).toBeInTheDocument()
})

it('shows an error when the backend fails', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response('boom', { status: 500 })),
  )
  renderStatus()
  expect(await screen.findByText('Backend unreachable')).toBeInTheDocument()
})
