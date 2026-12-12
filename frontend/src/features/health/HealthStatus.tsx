import { useHealth } from './useHealth'
import styles from './HealthStatus.module.css'

export function HealthStatus() {
  const { data, isPending, isError } = useHealth()

  if (isPending) {
    return (
      <span className={styles.pill}>
        <span aria-hidden="true" className={styles.dot} />
        Checking backend…
      </span>
    )
  }

  if (isError) {
    return (
      <span className={styles.pill}>
        <span aria-hidden="true" className={`${styles.dot} ${styles.dotError}`} />
        Backend unreachable
      </span>
    )
  }

  return (
    <span className={styles.pill}>
      <span aria-hidden="true" className={`${styles.dot} ${styles.dotOk}`} />
      Backend reachable · {data.status}
    </span>
  )
}
