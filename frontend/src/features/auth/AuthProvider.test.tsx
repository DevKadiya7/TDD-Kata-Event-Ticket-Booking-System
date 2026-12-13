import { act, render, screen, waitFor } from '@testing-library/react'
import { type ReactNode, useContext } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthContext, AuthProvider } from './AuthProvider'
import { clearToken, readToken, writeToken } from './authStorage'
import * as authApi from './authApi'

vi.mock('./authApi', () => ({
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

function AuthState() {
  const auth = useContext(AuthContext)
  if (!auth) {
    throw new Error('AuthState must be rendered inside AuthProvider')
  }

  return (
    <div>
      <output>{auth.status}</output>
      <output>{auth.user?.email ?? 'signed-out'}</output>
      <button onClick={() => void auth.logout()} type="button">
        Sign out
      </button>
    </div>
  )
}

function renderAuth(children: ReactNode = <AuthState />) {
  return render(<AuthProvider>{children}</AuthProvider>)
}

describe('authentication provider', () => {
  afterEach(() => {
    clearToken()
    vi.resetAllMocks()
  })

  it('starts signed out when there is no session token', async () => {
    renderAuth()

    expect(await screen.findByText('anonymous')).toBeInTheDocument()
    expect(screen.getByText('signed-out')).toBeInTheDocument()
    expect(authApi.getCurrentUser).not.toHaveBeenCalled()
  })

  it('restores the current user from the backend when a session token exists', async () => {
    writeToken('saved-session-token')
    vi.mocked(authApi.getCurrentUser).mockResolvedValue(user)

    renderAuth()

    expect(await screen.findByText('authenticated')).toBeInTheDocument()
    expect(screen.getByText('riya@example.com')).toBeInTheDocument()
    expect(authApi.getCurrentUser).toHaveBeenCalledOnce()
  })

  it('clears an invalid stored token when current-user verification is unauthorized', async () => {
    writeToken('expired-session-token')
    vi.mocked(authApi.getCurrentUser).mockRejectedValue({
      status: 401,
      message: 'Could not validate credentials',
    })

    renderAuth()

    expect(await screen.findByText('anonymous')).toBeInTheDocument()
    expect(readToken()).toBeNull()
  })

  it('signs out and removes the current session token', async () => {
    writeToken('saved-session-token')
    vi.mocked(authApi.getCurrentUser).mockResolvedValue(user)
    renderAuth()

    await screen.findByText('authenticated')
    await act(async () => {
      screen.getByRole('button', { name: 'Sign out' }).click()
    })

    await waitFor(() => expect(screen.getByText('anonymous')).toBeInTheDocument())
    expect(readToken()).toBeNull()
  })
})
