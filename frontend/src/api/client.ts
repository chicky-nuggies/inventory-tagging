import createClient from 'openapi-fetch'
import type { paths } from './schema'

export const api = createClient<paths>({
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? '/api',
  // Look up fetch per call so tests can stub it.
  fetch: (request) => globalThis.fetch(request),
})
