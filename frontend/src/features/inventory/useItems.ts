import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../api/client'
import type { components } from '../../api/schema'

export type Item = components['schemas']['ItemSummary']
export type ItemSort = components['schemas']['ItemSort']

const PAGE_SIZE = 100

export interface ItemFilters {
  search: string
  sort: ItemSort
}

function errorMessage(error: unknown): Error {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  return new Error(typeof detail === 'string' ? detail : 'Request failed. Please try again.')
}

export function useItems(filters: ItemFilters) {
  return useInfiniteQuery({
    queryKey: ['items', filters.search, filters.sort],
    queryFn: async ({ pageParam }) => {
      const { data, error } = await api.GET('/captures/items', {
        params: {
          query: {
            search: filters.search.trim() || undefined,
            sort: filters.sort,
            limit: PAGE_SIZE,
            offset: pageParam,
          },
        },
      })
      if (error) throw errorMessage(error)
      return data
    },
    initialPageParam: 0,
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === PAGE_SIZE ? pages.reduce((sum, page) => sum + page.length, 0) : undefined,
  })
}

export function useUpdateItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      id,
      body,
    }: {
      id: number
      body: { name?: string; description?: string }
    }) => {
      const { data, error } = await api.PATCH('/captures/items/{item_id}', {
        params: { path: { item_id: id } },
        body,
      })
      if (error) throw errorMessage(error)
      return data
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['items'] })
    },
  })
}

export function useDeleteItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { error } = await api.DELETE('/captures/items/{item_id}', {
        params: { path: { item_id: id } },
      })
      if (error) throw errorMessage(error)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['items'] })
    },
  })
}

export function useDeleteCapture() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (captureId: number) => {
      const { error } = await api.DELETE('/captures/{capture_id}', {
        params: { path: { capture_id: captureId } },
      })
      if (error) throw errorMessage(error)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['items'] })
    },
  })
}
