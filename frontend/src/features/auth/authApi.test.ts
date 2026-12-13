import axios from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { clearToken, writeToken } from './authStorage'

vi.mock('axios', () => {
  const instance = {
    get: vi.fn(),
    post: vi.fn(),
    interceptors: { request: { use: vi.fn() } },
  }
  return {
    default: {
      create: vi.fn(() => instance),
      isAxiosError: (error: unknown) =>
        typeof error === 'object' && error !== null && 'response' in error,
    },
  }
})

const user = {
  id: '550e8400-e29b-41d4-a716-446655440000',
  name: 'Riya Sharma',
  email: 'riya@example.com',
  role: 'USER' as const,
}

describe('authentication API client', () => {
  beforeEach(() => {
    vi.resetModules()
  })

  afterEach(() => {
    vi.clearAllMocks()
    clearToken()
  })

  it('posts the registration fields and returns the created user', async () => {
    const { register } = await import('./authApi')
    const client = vi.mocked(axios.create).mock.results[0]?.value
    vi.mocked(client.post).mockResolvedValue({
      data: { message: 'User registered successfully', user },
    })

    const result = await register({
      name: 'Riya Sharma',
      email: 'riya@example.com',
      password: 'secure-password',
    })

    expect(client.post).toHaveBeenCalledWith('/api/auth/register', {
      name: 'Riya Sharma',
      email: 'riya@example.com',
      password: 'secure-password',
    })
    expect(result.user).toEqual(user)
  })

  it('posts login credentials and returns the bearer token and user', async () => {
    const { login } = await import('./authApi')
    const client = vi.mocked(axios.create).mock.results[0]?.value
    vi.mocked(client.post).mockResolvedValue({
      data: { access_token: 'access-token', token_type: 'bearer', user },
    })

    await expect(login({ email: 'riya@example.com', password: 'secure-password' })).resolves.toEqual(
      { accessToken: 'access-token', tokenType: 'bearer', user },
    )
    expect(client.post).toHaveBeenCalledWith('/api/auth/login', {
      email: 'riya@example.com',
      password: 'secure-password',
    })
  })

  it('attaches the session bearer token to the current-user request', async () => {
    const { getCurrentUser } = await import('./authApi')
    const client = vi.mocked(axios.create).mock.results[0]?.value
    const requestInterceptor = vi.mocked(client.interceptors.request.use).mock.calls[0]?.[0]
    writeToken('session-access-token')
    vi.mocked(client.get).mockResolvedValue({ data: user })

    await expect(getCurrentUser()).resolves.toEqual(user)

    expect(client.get).toHaveBeenCalledWith('/api/auth/me')
    expect(requestInterceptor?.({ headers: {} })).toMatchObject({
      headers: { Authorization: 'Bearer session-access-token' },
    })
  })

  it('surfaces the backend response for invalid credentials without leaking request data', async () => {
    const { login } = await import('./authApi')
    const client = vi.mocked(axios.create).mock.results[0]?.value
    const backendError = {
      response: { status: 401, data: { detail: 'Invalid email or password' } },
    }
    vi.mocked(client.post).mockRejectedValue(backendError)

    await expect(login({ email: 'riya@example.com', password: 'wrong-password' })).rejects.toMatchObject(
      { status: 401, message: 'Invalid email or password' },
    )
  })
})
