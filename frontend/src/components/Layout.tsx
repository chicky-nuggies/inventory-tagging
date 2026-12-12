import { NavLink, Outlet } from 'react-router-dom'

export function Layout() {
  return (
    <>
      <nav>
        <NavLink to="/">Home</NavLink>
        <NavLink to="/captures">Captures</NavLink>
      </nav>
      <Outlet />
    </>
  )
}
