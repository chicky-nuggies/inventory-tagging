import { Link, NavLink, Outlet } from 'react-router-dom'
import { HealthStatus } from '../features/health/HealthStatus'
import styles from './Layout.module.css'

export function Layout() {
  return (
    <>
      <header className={styles.header}>
        <div className={styles.bar}>
          <Link className={styles.brand} to="/">
            Inventory tagging
          </Link>
          <nav aria-label="Primary" className={styles.nav}>
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                isActive ? `${styles.link} ${styles.active}` : styles.link
              }
            >
              Home
            </NavLink>
            <NavLink
              to="/captures"
              className={({ isActive }) =>
                isActive ? `${styles.link} ${styles.active}` : styles.link
              }
            >
              Captures
            </NavLink>
            <NavLink
              to="/inventory"
              className={({ isActive }) =>
                isActive ? `${styles.link} ${styles.active}` : styles.link
              }
            >
              Inventory
            </NavLink>
          </nav>
          <span className={styles.status}>
            <HealthStatus />
          </span>
        </div>
      </header>
      <Outlet />
    </>
  )
}
