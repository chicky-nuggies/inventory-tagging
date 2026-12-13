import { useState } from 'react'
import { formatSeconds } from '../captures/formatSeconds'
import type { Item } from './useItems'
import styles from './InventoryItemCard.module.css'

const apiBase = import.meta.env.VITE_API_BASE_URL ?? '/api'

function formatDate(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(new Date(iso))
}

interface InventoryItemCardProps {
  item: Item
  saving: boolean
  error: string | null
  onSave: (id: number, body: { name: string; description: string }) => Promise<void>
  onDeleteItem: (id: number) => void
  onDeleteCapture: (captureId: number) => void
}

export function InventoryItemCard({
  item,
  saving,
  error,
  onSave,
  onDeleteItem,
  onDeleteCapture,
}: InventoryItemCardProps) {
  const [editing, setEditing] = useState(false)
  const [confirmingItemDelete, setConfirmingItemDelete] = useState(false)
  const [confirmingCaptureDelete, setConfirmingCaptureDelete] = useState(false)
  const [name, setName] = useState(item.name)
  const [description, setDescription] = useState(item.description)

  const edited = item.updated_at !== item.created_at

  return (
    <article className={styles.card}>
      <figure className={styles.frame}>
        <img
          className={styles.image}
          // Versioned by created_at so a recycled id (existing databases) can't
          // serve a deleted item's cached image under this item's name.
          src={`${apiBase}/captures/items/${item.id}/image?v=${encodeURIComponent(item.created_at)}`}
          alt={item.description}
        />
        <span className={styles.badge}>{formatSeconds(item.seconds)}</span>
      </figure>
      <div className={styles.body}>
        {!editing ? (
          <>
            <h3>{item.name}</h3>
            <p className={styles.description}>{item.description}</p>
            <p className={styles.meta}>
              Added {formatDate(item.created_at)}
              {edited ? ` · edited ${formatDate(item.updated_at)}` : ''}
            </p>
            {error && <p className={styles.error}>{error}</p>}
            {confirmingItemDelete ? (
              <div className={styles.confirm}>
                <p>Delete this item for good?</p>
                <div className={styles.actions}>
                  <button
                    type="button"
                    className={styles.danger}
                    onClick={() => onDeleteItem(item.id)}
                  >
                    Confirm delete
                  </button>
                  <button
                    type="button"
                    className={styles.ghost}
                    onClick={() => setConfirmingItemDelete(false)}
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div className={styles.actions}>
                <button
                  type="button"
                  className={styles.secondary}
                  onClick={() => {
                    setName(item.name)
                    setDescription(item.description)
                    setEditing(true)
                  }}
                >
                  Edit
                </button>
                <button
                  type="button"
                  className={styles.ghost}
                  onClick={() => setConfirmingItemDelete(true)}
                >
                  Delete
                </button>
              </div>
            )}
          </>
        ) : (
          <>
            <label className={styles.field}>
              Name
              <input value={name} onChange={(event) => setName(event.target.value)} />
            </label>
            <label className={styles.field}>
              Description
              <textarea
                value={description}
                rows={3}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
            {error && <p className={styles.error}>{error}</p>}
            <div className={styles.actions}>
              <button
                type="button"
                className={styles.primary}
                disabled={saving || !name.trim() || !description.trim()}
                onClick={async () => {
                  try {
                    await onSave(item.id, {
                      name: name.trim(),
                      description: description.trim(),
                    })
                    setEditing(false)
                  } catch {
                    // Stay in edit mode; the mutation error is shown above the form.
                  }
                }}
              >
                {saving ? 'Saving…' : 'Save'}
              </button>
              <button
                type="button"
                className={styles.ghost}
                onClick={() => {
                  setEditing(false)
                  setConfirmingCaptureDelete(false)
                }}
              >
                Cancel
              </button>
            </div>
            <div className={styles.dangerZone}>
              {confirmingCaptureDelete ? (
                <div className={styles.confirm}>
                  <p>Delete this item and every other item from the same upload?</p>
                  <div className={styles.actions}>
                    <button
                      type="button"
                      className={styles.danger}
                      onClick={() => onDeleteCapture(item.capture_id)}
                    >
                      Delete whole upload
                    </button>
                    <button
                      type="button"
                      className={styles.ghost}
                      onClick={() => setConfirmingCaptureDelete(false)}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className={styles.actions}>
                  <button
                    type="button"
                    className={styles.danger}
                    onClick={() => setConfirmingCaptureDelete(true)}
                  >
                    Delete whole upload
                  </button>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </article>
  )
}
