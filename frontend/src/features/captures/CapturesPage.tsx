import { useState } from 'react'
import { ItemCard } from './ItemCard'
import { useAnalyzeVideo } from './useAnalyzeVideo'
import styles from './CapturesPage.module.css'

export function CapturesPage() {
  const [video, setVideo] = useState<File | null>(null)
  const analyze = useAnalyzeVideo()

  return (
    <main>
      <h1>Captures</h1>
      <p>Upload a video of clothes being taken out and shown one at a time.</p>
      <label htmlFor="video">Video</label>{' '}
      <input
        id="video"
        type="file"
        accept="video/*"
        onChange={(event) => setVideo(event.target.files?.[0] ?? null)}
      />{' '}
      <button
        type="button"
        disabled={video === null || analyze.isPending}
        onClick={() => {
          if (video) analyze.mutate(video)
        }}
      >
        {analyze.isPending ? 'Analysing…' : 'Analyse video'}
      </button>
      {analyze.isPending && <p>Analysing the video. This takes about 30 seconds.</p>}
      {analyze.isError && <p role="alert">Analysis failed. Please try again.</p>}
      {analyze.data &&
        (analyze.data.items.length > 0 ? (
          <div className={styles.grid}>
            {analyze.data.items.map((item) => (
              <ItemCard key={`${item.seconds}-${item.name}`} item={item} />
            ))}
          </div>
        ) : (
          <p>No clothing items were found in this video.</p>
        ))}
    </main>
  )
}
