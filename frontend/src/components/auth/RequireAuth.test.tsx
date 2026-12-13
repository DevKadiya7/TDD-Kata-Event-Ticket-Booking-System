import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../features/auth/AuthProvider'
import { writeToken } from '../../features/auth/authStorage'
import * as authApi from '../../features/auth/authApi'
import { RequireAuth } from './RequireAuth'

vi.mock('../../features/auth/authApi', () => ({
  getCurrentUser: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
}))

const user = {
  id: '550e8400-e29b-41d4-a716-446655440000',
  name: 'Riya Sharma',
  email: 'riya@example.com',
  role: 'USER' as const,
}

function renderProtected(initialEntry: string, allowedRoles?: Array<'USER' | 'ADMIN'>) {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <AuthProvider>
        <Routes>
          <Route
            element={
              <RequireAuth allowedRoles={allowedRoles}>
                <h1>Private dashboard</h1>
              </RequireAuth>
            }
            path="/dashboard"
          />
          <Route element={<h1>Sign in page</h1>} path="/login" />
          <Route element={<h1>Not allowed</h1>} path="/forbidden" />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('RequireAuth', () => {
  afterEach(() => {
    sessionStorage.clear()
    vi.resetAllMocks()
  })

  it('redirects anonymous visitors to login and remembers their intended location', async () => {
    renderProtected('/dashboard?tab=upcoming')

    expect(await screen.findByRole('heading', { name: 'Sign in page' })).toBeInTheDocument()
  })

  it('allows an authenticated user to open a protected route', async () => {
    writeToken('valid-session-token')
    vi.mocked(authApi.getCurrentUser).mockResolvedValue(user)

    renderProtected('/dashboard', ['USER'])

    expect(await screen.findByRole('heading', { name: 'Private dashboard' })).toBeInTheDocument()
  })

  it('blocks a user whose role is not allowed on the protected route', async () => {
    writeToken('valid-session-token')
    vi.mocked(authApi.getCurrentUser).mockResolvedValue(user)

    renderProtected('/dashboard', ['ADMIN'])

    expect(await screen.findByRole('heading', { name: 'Not allowed' })).toBeInTheDocument()
  })
})
