import { Link } from 'react-router-dom'
import styles from './HomePage.module.css'

export function HomePage() {
  return (
    <main className={styles.page}>
      <h1>Tag a rail of clothes from one video</h1>
      <p className={styles.lead}>
        Film each piece being taken out and held up, one at a time. Inventory tagging picks the
        clearest frame of every item and names it, so the cards are ready to copy into your
        listings.
      </p>

      <ol className={styles.steps}>
        <li>
          <strong>Film one piece at a time.</strong> Hold each item steady, filling the frame,
          before moving on to the next.
        </li>
        <li>
          <strong>Keep the clip under 5 minutes.</strong> Videos longer than 300 seconds are
          rejected — split a long rail into two clips.
        </li>
        <li>
          <strong>Review your inventory.</strong> Analysis takes about 30 seconds. Found items are
          saved, so you can edit or delete them later on the Inventory page.
        </li>
      </ol>

      <div className={styles.actions}>
        <Link className={styles.cta} to="/captures">
          Analyse a video
        </Link>
        <p className={styles.note}>You will need a video already filmed, or film one now.</p>
      </div>
    </main>
  )
}
