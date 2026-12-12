import type { components } from '../../api/schema'
import { formatSeconds } from './formatSeconds'
import styles from './ItemCard.module.css'

type Item = components['schemas']['ItemCard']

export function ItemCard({ item }: { item: Item }) {
  return (
    <article className={styles.card}>
      <figure className={styles.frame}>
        <img className={styles.image} src={item.image} alt={item.description} />
        <span className={styles.badge}>{formatSeconds(item.seconds)}</span>
      </figure>
      <div className={styles.body}>
        <span className={styles.category}>{item.category}</span>
        <h3>{item.name}</h3>
        <p className={styles.description}>{item.description}</p>
        <p className={styles.time}>Best frame at {formatSeconds(item.seconds)}</p>
      </div>
    </article>
  )
}
