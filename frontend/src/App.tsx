import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { CapturesPage } from './features/captures/CapturesPage'
import { HealthStatus } from './features/health/HealthStatus'

const queryClient = new QueryClient()

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route
              index
              element={
                <main>
                  <h1>Inventory tagging</h1>
                  <HealthStatus />
                </main>
              }
            />
            <Route path="captures" element={<CapturesPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
