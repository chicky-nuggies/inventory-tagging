import { useEffect, useRef, useState } from 'react'
import { ItemCard } from './ItemCard'
import { formatFileSize, formatSeconds } from './formatSeconds'
import { useAnalyzeVideo } from './useAnalyzeVideo'
import styles from './CapturesPage.module.css'

const MAX_VIDEO_SECONDS = 120

export function CapturesPage() {
  const [video, setVideo] = useState<File | null>(null)
  const [duration, setDuration] = useState<number | undefined>(undefined)
  const [objectUrl, setObjectUrl] = useState<string | undefined>(undefined)
  const [dragging, setDragging] = useState(false)
  const [copied, setCopied] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const analyze = useAnalyzeVideo()

  const tooLong = duration !== undefined && duration > MAX_VIDEO_SECONDS

  useEffect(() => {
    if (!analyze.isPending) return
    const startedAt = Date.now()
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - startedAt) / 1000)), 1000)
    return () => clearInterval(timer)
  }, [analyze.isPending])

  useEffect(() => {
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [objectUrl])

  function pickFile(file: File | null) {
    if (objectUrl) URL.revokeObjectURL(objectUrl)
    setVideo(file)
    setDuration(undefined)
    setCopied(false)
    setObjectUrl(
      file && typeof URL.createObjectURL === 'function' ? URL.createObjectURL(file) : undefined,
    )
    if (file) analyze.reset()
  }

  function resetAll() {
    pickFile(null)
    analyze.reset()
    if (inputRef.current) inputRef.current.value = ''
  }

  async function copyItemList() {
    const items = analyze.data?.items ?? []
    const text = items
      .map(
        (item, index) =>
          `${index + 1}. ${item.name} — ${item.description} (best frame at ${formatSeconds(item.seconds)})`,
      )
      .join('\n')
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  const itemCount = analyze.data?.items.length ?? 0
  const errorHint = /120|long|duration/i.test(analyze.error?.message ?? '')
    ? 'Trim the clip to under 2 minutes, or split it into two shorter clips, then try again.'
    : 'Check the video shows clothing taken out one item at a time, then try again.'

  return (
    <main className={styles.page}>
      <h1>Captures</h1>
      <p className={styles.lead}>
        Upload a video of clothes being taken out and shown one at a time — each item held steady
        for a moment, filling the frame. Up to 2 minutes (120 seconds) per clip.
      </p>

      <div className={styles.field}>
        <label htmlFor="video" className={styles.fieldLabel}>
          Video
        </label>
        <div
          className={`${styles.dropzone} ${dragging ? styles.dragging : ''}`}
          onClick={() => inputRef.current?.click()}
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault()
            setDragging(false)
            pickFile(event.dataTransfer.files?.[0] ?? null)
          }}
        >
          <span className={styles.choose}>Choose a video</span>
          <span className={styles.hint}>or drag and drop it here</span>
          <input
            ref={inputRef}
            id="video"
            className={styles.fileInput}
            type="file"
            accept="video/*"
            onChange={(event) => pickFile(event.target.files?.[0] ?? null)}
          />
        </div>
      </div>

      {video && (
        <video
          aria-hidden="true"
          tabIndex={-1}
          className={styles.probe}
          preload="metadata"
          src={objectUrl}
          onLoadedMetadata={(event) => {
            const next = event.currentTarget.duration
            if (Number.isFinite(next)) setDuration(next)
          }}
        />
      )}

      {video && (
        <div className={styles.fileSummary}>
          <div>
            <p className={styles.fileName}>{video.name}</p>
            <p className={styles.fileMeta}>
              {formatFileSize(video.size)}
              {duration !== undefined ? ` · ${formatSeconds(duration)} long` : ''}
            </p>
          </div>
          <button type="button" className={styles.ghost} onClick={resetAll}>
            Remove video
          </button>
        </div>
      )}

      {tooLong && (
        <p role="alert" className={styles.warning}>
          This clip is {formatSeconds(duration)} long. Videos over 2:00 (120 seconds) are rejected —
          trim it or split it into shorter clips, then choose the shorter clip.
        </p>
      )}

      <div className={styles.actions}>
        <button
          type="button"
          className={styles.primary}
          disabled={video === null || analyze.isPending || tooLong}
          onClick={() => {
            if (video) {
              setElapsed(0)
              analyze.mutate(video)
            }
          }}
        >
          {analyze.isPending ? 'Analysing…' : 'Analyse video'}
        </button>
        <p className={styles.note}>
          Analysis takes about 30 seconds. Results are not saved — copying them before you leave
          keeps them.
        </p>
      </div>

      {analyze.isPending && (
        <div className={styles.pending} role="status" aria-live="polite">
          <div aria-hidden="true" className={styles.track}>
            <span className={styles.bar} />
          </div>
          <p>
            Analysing the video… {elapsed}s elapsed. This usually takes about 30 seconds — keep this
            page open. Refreshing will lose the video.
          </p>
          <div aria-hidden="true" className={styles.grid}>
            {Array.from({ length: 6 }, (_, index) => (
              <div key={index} className={styles.skeleton}>
                <span className={styles.skeletonImage} />
                <span className={styles.skeletonLine} />
                <span className={styles.skeletonLineShort} />
              </div>
            ))}
          </div>
        </div>
      )}

      {analyze.isError && (
        <div className={styles.errorBox}>
          <p role="alert" className={styles.error}>
            {analyze.error.message}
          </p>
          <p>{errorHint}</p>
        </div>
      )}

      {analyze.data && !analyze.isPending && (
        <>
          {itemCount > 0 ? (
            <>
              <div className={styles.resultsHeader}>
                <div>
                  <h2>Items found</h2>
                  <p className={styles.count}>
                    {itemCount} {itemCount === 1 ? 'item' : 'items'} found in this video
                  </p>
                </div>
                <div className={styles.resultsActions}>
                  <button type="button" className={styles.secondary} onClick={copyItemList}>
                    {copied ? 'Copied' : 'Copy item list'}
                  </button>
                  <button type="button" className={styles.secondary} onClick={resetAll}>
                    Analyse another video
                  </button>
                </div>
              </div>
              <div className={styles.grid}>
                {analyze.data.items.map((item, index) => (
                  <ItemCard key={`${item.seconds}-${item.name}-${index}`} item={item} />
                ))}
              </div>
            </>
          ) : (
            <div className={styles.empty}>
              <p>No clothing items were found in this video.</p>
              <p>
                Try filming one item at a time, held steady and filling the frame, then analyse
                again.
              </p>
            </div>
          )}
        </>
      )}
    </main>
  )
}
