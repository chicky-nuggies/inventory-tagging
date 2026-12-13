import { useState } from 'react'
import { Link } from 'react-router-dom'
import { InventoryItemCard } from './InventoryItemCard'
import {
  useCategoryCounts,
  useDeleteCapture,
  useDeleteItem,
  useItems,
  useUpdateItem,
  type Category,
  type Item,
  type ItemSort,
} from './useItems'
import styles from './InventoryPage.module.css'

export function InventoryPage() {
  const [category, setCategory] = useState<Category | null>(null)
  const [search, setSearch] = useState('')
  // Best match ranks search results; with no search the API lists newest first.
  const [sort, setSort] = useState<ItemSort>('relevance')

  const itemsQuery = useItems({ category, search, sort })
  const countsQuery = useCategoryCounts()
  const updateItem = useUpdateItem()
  const deleteItem = useDeleteItem()
  const deleteCapture = useDeleteCapture()

  const counts = countsQuery.data ?? []
  const total = counts.reduce((sum, row) => sum + row.count, 0)
  const categories = counts.map((row) => row.category)
  const items = itemsQuery.data?.pages.flatMap((page) => page) ?? []
  const noFilters = category === null && search.trim() === ''

  // A failed mutation is shown only on the card(s) it was aimed at.
  function errorForItem(item: Item): string | null {
    if (updateItem.isError && updateItem.variables?.id === item.id) return updateItem.error.message
    if (deleteItem.isError && deleteItem.variables === item.id) return deleteItem.error.message
    if (deleteCapture.isError && deleteCapture.variables === item.capture_id) {
      return deleteCapture.error.message
    }
    return null
  }

  return (
    <main className={styles.page}>
      <h1>Inventory</h1>
      <p className={styles.lead}>
        Everything found in your uploaded videos — edit the details the model got wrong, or delete
        what you no longer have.
      </p>

      <div className={styles.toolbar}>
        <label className={`${styles.field} ${styles.search}`}>
          Search inventory
          <input
            type="search"
            placeholder="Name or description…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <label className={styles.field}>
          Sort
          <select value={sort} onChange={(event) => setSort(event.target.value as ItemSort)}>
            <option value="relevance">Best match</option>
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
            <option value="name">Name A–Z</option>
          </select>
        </label>
      </div>

      <div className={styles.chips} aria-label="Filter by category">
        <button
          type="button"
          className={`${styles.chip} ${category === null ? styles.chipActive : ''}`}
          aria-pressed={category === null}
          onClick={() => setCategory(null)}
        >
          All ({total})
        </button>
        {counts.map((row) => (
          <button
            key={row.category}
            type="button"
            className={`${styles.chip} ${category === row.category ? styles.chipActive : ''}`}
            aria-pressed={category === row.category}
            onClick={() => setCategory(row.category)}
          >
            {row.category} ({row.count})
          </button>
        ))}
      </div>

      {itemsQuery.isPending && (
        <p role="status" aria-live="polite">
          Loading inventory…
        </p>
      )}

      {itemsQuery.isError && (
        <p role="alert" className={styles.errorBox}>
          {itemsQuery.error.message}
        </p>
      )}

      {!itemsQuery.isPending && !itemsQuery.isError && items.length === 0 && (
        <div className={styles.empty}>
          {total === 0 && noFilters ? (
            <>
              <p>No items saved yet.</p>
              <p>Upload a video on the Captures page and what the model finds lands here.</p>
              <Link className={styles.secondary} to="/captures">
                Analyse a video
              </Link>
            </>
          ) : (
            <>
              <p>No items match this filter.</p>
              <button
                type="button"
                className={styles.secondary}
                onClick={() => {
                  setCategory(null)
                  setSearch('')
                }}
              >
                Clear filters
              </button>
            </>
          )}
        </div>
      )}

      {items.length > 0 && (
        <>
          <p className={styles.count}>
            {items.length} {items.length === 1 ? 'item' : 'items'}
            {noFilters ? '' : ' matching'} · {total} saved in total
          </p>
          <div className={styles.grid}>
            {items.map((item) => (
              <InventoryItemCard
                key={item.id}
                item={item}
                categories={categories}
                saving={updateItem.isPending}
                error={errorForItem(item)}
                onSave={async (id, body) => {
                  await updateItem.mutateAsync({ id, body })
                }}
                onDeleteItem={(id) => deleteItem.mutate(id)}
                onDeleteCapture={(captureId) => deleteCapture.mutate(captureId)}
              />
            ))}
          </div>
          {itemsQuery.hasNextPage && (
            <button
              type="button"
              className={`${styles.secondary} ${styles.loadMore}`}
              disabled={itemsQuery.isFetchingNextPage}
              onClick={() => itemsQuery.fetchNextPage()}
            >
              {itemsQuery.isFetchingNextPage ? 'Loading…' : 'Load more items'}
            </button>
          )}
        </>
      )}
    </main>
  )
}
