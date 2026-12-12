import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { InventoryPage } from './InventoryPage'

interface Summary {
  id: number
  capture_id: number
  name: string
  description: string
  category: string
  seconds: number
  created_at: string
  updated_at: string
}

const TEE: Summary = {
  id: 1,
  capture_id: 10,
  name: 'grey graphic T-shirt',
  description: 'Light grey tee with red lettering',
  category: 'top',
  seconds: 4,
  created_at: '2026-12-11T10:00:00Z',
  updated_at: '2026-12-11T10:00:00Z',
}

const JEANS: Summary = {
  id: 2,
  capture_id: 10,
  name: 'blue jeans',
  description: 'Blue denim jeans',
  category: 'pants',
  seconds: 9,
  created_at: '2026-12-10T10:00:00Z',
  updated_at: '2026-12-10T10:00:00Z',
}

const CATEGORIES = ['top', 'pants', 'outerwear', 'dress', 'footwear', 'socks', 'accessory', 'other']

interface RecordedCall {
  method: string
  path: string
  search: string
  body: unknown
}

let state: Summary[] = []
let calls: RecordedCall[] = []

function counts() {
  return CATEGORIES.map((category) => ({
    category,
    count: state.filter((item) => item.category === category).length,
  }))
}

function stubFetch(initial: Summary[]) {
  state = initial.map((item) => ({ ...item }))
  calls = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const raw = input instanceof Request ? input.url : String(input)
      const url = new URL(raw, 'http://localhost')
      const method = init?.method ?? (input instanceof Request ? input.method : 'GET')
      // openapi-fetch passes a single Request, so the JSON body is read off it.
      let bodyText = init?.body ? String(init.body) : ''
      if (!bodyText && input instanceof Request) bodyText = await input.clone().text()
      const body: unknown = bodyText ? JSON.parse(bodyText) : null
      calls.push({ method, path: url.pathname, search: url.search, body })

      const imageMatch = url.pathname.match(/\/captures\/items\/(\d+)\/image$/)
      if (imageMatch) {
        return new Response(new Uint8Array([1]), {
          headers: { 'content-type': 'image/jpeg' },
        })
      }
      if (url.pathname.endsWith('/captures/items/counts')) return Response.json(counts())
      if (url.pathname.endsWith('/captures/items')) {
        const category = url.searchParams.get('category')
        const search = url.searchParams.get('search')?.toLowerCase() ?? ''
        const sort = url.searchParams.get('sort') ?? 'newest'
        const limit = Number(url.searchParams.get('limit') ?? 100)
        const offset = Number(url.searchParams.get('offset') ?? 0)
        const filtered = state
          .filter(
            (item) =>
              (!category || item.category === category) &&
              (!search ||
                item.name.toLowerCase().includes(search) ||
                item.description.toLowerCase().includes(search)),
          )
          .sort((a, b) =>
            sort === 'name'
              ? a.name.localeCompare(b.name)
              : sort === 'oldest'
                ? a.created_at.localeCompare(b.created_at) || a.id - b.id
                : b.created_at.localeCompare(a.created_at) || b.id - a.id,
          )
        return Response.json(filtered.slice(offset, offset + limit))
      }
      const itemMatch = url.pathname.match(/\/captures\/items\/(\d+)$/)
      if (itemMatch && method === 'PATCH') {
        const item = state.find((candidate) => candidate.id === Number(itemMatch[1]))
        if (!item) return Response.json({ detail: 'Item not found' }, { status: 404 })
        Object.assign(item, body, { updated_at: '2026-12-12T10:00:00Z' })
        return Response.json(item)
      }
      if (itemMatch && method === 'DELETE') {
        state = state.filter((item) => item.id !== Number(itemMatch[1]))
        return new Response(null, { status: 204 })
      }
      const captureMatch = url.pathname.match(/\/captures\/(\d+)$/)
      if (captureMatch && method === 'DELETE') {
        state = state.filter((item) => item.capture_id !== Number(captureMatch[1]))
        return new Response(null, { status: 204 })
      }
      return Response.json({ detail: 'not found' }, { status: 404 })
    }),
  )
}

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <InventoryPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('shows saved items with images from the image endpoint', async () => {
  stubFetch([TEE, JEANS])
  renderPage()

  expect(await screen.findByText('grey graphic T-shirt')).toBeInTheDocument()
  expect(screen.getByText('blue jeans')).toBeInTheDocument()
  expect(screen.getByText('top (1)')).toBeInTheDocument()
  expect(screen.getByText('pants (1)')).toBeInTheDocument()
  const image = screen.getByRole('img', { name: 'Light grey tee with red lettering' })
  expect(image.getAttribute('src')).toContain('/captures/items/1/image')
  expect(screen.getByText(/Added 11 Dec 2026/)).toBeInTheDocument()
})

it('filters by category chip and by search text via the API', async () => {
  stubFetch([TEE, JEANS])
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('grey graphic T-shirt')

  await user.click(screen.getByRole('button', { name: 'pants (1)' }))
  await waitFor(() => expect(screen.queryByText('grey graphic T-shirt')).not.toBeInTheDocument())
  expect(screen.getByText('blue jeans')).toBeInTheDocument()
  expect(calls.some((call) => call.search.includes('category=pants'))).toBe(true)

  await user.click(screen.getByRole('button', { name: 'All (2)' }))
  await user.type(screen.getByLabelText('Search inventory'), 'graphic')
  await waitFor(() => expect(screen.queryByText('blue jeans')).not.toBeInTheDocument())
  expect(screen.getByText('grey graphic T-shirt')).toBeInTheDocument()
  expect(calls.some((call) => call.search.includes('search=graphic'))).toBe(true)
})

it('edits an item inline and PATCHes the change', async () => {
  stubFetch([TEE, JEANS])
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('grey graphic T-shirt')

  await user.click(screen.getAllByRole('button', { name: 'Edit' })[0])
  const nameInput = screen.getByLabelText('Name')
  await user.clear(nameInput)
  await user.type(nameInput, 'renamed tee')
  await user.selectOptions(screen.getByLabelText('Category'), 'other')
  await user.click(screen.getByRole('button', { name: 'Save' }))

  expect(await screen.findByText('renamed tee')).toBeInTheDocument()
  const patch = calls.find((call) => call.method === 'PATCH')
  expect(patch?.path).toContain('/captures/items/1')
  expect(patch?.body).toEqual({
    name: 'renamed tee',
    description: 'Light grey tee with red lettering',
    category: 'other',
  })
  expect(screen.getByText(/edited 12 Dec 2026/)).toBeInTheDocument()
})

it('deletes an item after confirming', async () => {
  stubFetch([TEE, JEANS])
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('grey graphic T-shirt')

  await user.click(screen.getAllByRole('button', { name: 'Delete' })[0])
  await user.click(screen.getByRole('button', { name: 'Confirm delete' }))

  await waitFor(() => expect(screen.queryByText('grey graphic T-shirt')).not.toBeInTheDocument())
  expect(screen.getByText('blue jeans')).toBeInTheDocument()
  expect(
    calls.some((call) => call.method === 'DELETE' && call.path.endsWith('/captures/items/1')),
  ).toBe(true)
})

it('deletes a whole upload from the edit panel', async () => {
  stubFetch([TEE, JEANS])
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('grey graphic T-shirt')

  await user.click(screen.getAllByRole('button', { name: 'Edit' })[0])
  await user.click(screen.getByRole('button', { name: /delete whole upload/i }))
  await user.click(screen.getByRole('button', { name: 'Delete whole upload' }))

  await waitFor(() => expect(screen.queryByText('grey graphic T-shirt')).not.toBeInTheDocument())
  expect(calls.some((call) => call.method === 'DELETE' && call.path.endsWith('/captures/10'))).toBe(
    true,
  )
})

it('shows an empty state when nothing is saved, and when a filter matches nothing', async () => {
  stubFetch([])
  renderPage()

  expect(await screen.findByText('No items saved yet.')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: /analyse a video/i })).toHaveAttribute(
    'href',
    '/captures',
  )

  cleanup()
  stubFetch([TEE])
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('grey graphic T-shirt')
  await user.type(screen.getByLabelText('Search inventory'), 'zzz')
  expect(await screen.findByText('No items match this filter.')).toBeInTheDocument()
})

it('sorts by oldest and by name via the API sort param', async () => {
  const alphaOld: Summary = {
    ...TEE,
    id: 3,
    name: 'alpha top',
    created_at: '2026-12-10T10:00:00Z',
    updated_at: '2026-12-10T10:00:00Z',
  }
  const zebraNew: Summary = {
    ...JEANS,
    id: 4,
    name: 'zebra pants',
    created_at: '2026-12-11T10:00:00Z',
    updated_at: '2026-12-11T10:00:00Z',
  }
  stubFetch([alphaOld, zebraNew])
  const { container } = renderPage()
  const user = userEvent.setup()
  await screen.findByText('zebra pants')
  const headings = () =>
    Array.from(container.querySelectorAll('h3')).map((heading) => heading.textContent)

  expect(headings()).toEqual(['zebra pants', 'alpha top'])
  await user.selectOptions(screen.getByLabelText('Sort'), 'oldest')
  await waitFor(() => expect(headings()).toEqual(['alpha top', 'zebra pants']))
  await user.selectOptions(screen.getByLabelText('Sort'), 'name')
  await waitFor(() => expect(headings()).toEqual(['alpha top', 'zebra pants']))
  expect(calls.some((call) => call.search.includes('sort=name'))).toBe(true)
})

it('loads more items beyond the first page instead of truncating', async () => {
  const many: Summary[] = Array.from({ length: 101 }, (_, index) => ({
    ...TEE,
    id: index + 1,
    name: `item ${index + 1}`,
    description: `description ${index + 1}`,
  }))
  stubFetch(many)
  renderPage()
  const user = userEvent.setup()
  await screen.findByText('item 101')

  expect(screen.queryByText('item 1')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: /load more items/i }))
  expect(await screen.findByText('item 1')).toBeInTheDocument()
  expect(calls.some((call) => call.search.includes('offset=100'))).toBe(true)
})
