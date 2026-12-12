import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it } from 'vitest'
import { HomePage } from './HomePage'

afterEach(() => cleanup())

it('explains the filming brief and links to captures', () => {
  render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  )

  expect(screen.getByRole('heading', { name: /tag a rail of clothes/i })).toBeInTheDocument()
  expect(screen.getByText(/keep the clip under 2 minutes/i)).toBeInTheDocument()
  expect(screen.getByText(/found items are saved/i)).toBeInTheDocument()
  expect(screen.getByRole('link', { name: /analyse a video/i })).toHaveAttribute(
    'href',
    '/captures',
  )
})
