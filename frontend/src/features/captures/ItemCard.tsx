import type { components } from '../../api/schema'
import styles from './ItemCard.module.css'

type Item = components['schemas']['ItemCard']

function formatSeconds(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
}

export function ItemCard({ item }: { item: Item }) {
  return (
    <article className={styles.card}>
      <img className={styles.image} src={item.image} alt={item.name} />
      <h3>{item.name}</h3>
      <p>{item.description}</p>
      <p className={styles.time}>{formatSeconds(item.seconds)}</p>
    </article>
  )
}
