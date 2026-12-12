import { useHealth } from './useHealth'

export function HealthStatus() {
  const { data, isPending, isError } = useHealth()

  if (isPending) return <p>Checking backend...</p>
  if (isError) return <p>Backend unreachable</p>
  return <p>Backend status: {data.status}</p>
}
