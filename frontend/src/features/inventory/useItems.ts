import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../api/client'
import type { components } from '../../api/schema'

export type Item = components['schemas']['ItemSummary']
export type Category = components['schemas']['Category']
export type CategoryCount = components['schemas']['CategoryCount']
export type ItemSort = components['schemas']['ItemSort']

const PAGE_SIZE = 100

export interface ItemFilters {
  category: Category | null
  search: string
  sort: ItemSort
}

function errorMessage(error: unknown): Error {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  return new Error(typeof detail === 'string' ? detail : 'Request failed. Please try again.')
}

export function useItems(filters: ItemFilters) {
  return useInfiniteQuery({
    queryKey: ['items', filters.category, filters.search, filters.sort],
    queryFn: async ({ pageParam }) => {
      const { data, error } = await api.GET('/captures/items', {
        params: {
          query: {
            category: filters.category ?? undefined,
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

export function useCategoryCounts() {
  return useQuery({
    queryKey: ['item-counts'],
    queryFn: async () => {
      const { data, error } = await api.GET('/captures/items/counts')
      if (error) throw errorMessage(error)
      return data
    },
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
      body: { name?: string; description?: string; category?: Category }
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
      await queryClient.invalidateQueries({ queryKey: ['item-counts'] })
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
      await queryClient.invalidateQueries({ queryKey: ['item-counts'] })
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
      await queryClient.invalidateQueries({ queryKey: ['item-counts'] })
    },
  })
}
