import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { AuthProvider } from '../../features/auth/AuthProvider'
import { SiteHeader } from './SiteHeader'

describe('site header authentication links', () => {
  it('lets anonymous visitors reach sign in and account creation', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <SiteHeader />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: /sign in/i })).toHaveAttribute('href', '/login')
    expect(screen.getByRole('link', { name: /join morrow/i })).toHaveAttribute(
      'href',
      '/register',
    )
  })
})
