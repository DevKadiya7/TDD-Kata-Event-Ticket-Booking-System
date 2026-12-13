import { afterEach, describe, expect, it } from 'vitest'
import { clearToken, readToken, writeToken } from './authStorage'

describe('session token storage', () => {
  afterEach(() => {
    sessionStorage.clear()
  })

  it('stores and reads the access token from the current browser session', () => {
    writeToken('session-access-token')

    expect(readToken()).toBe('session-access-token')
  })

  it('returns null when the browser session has no token', () => {
    expect(readToken()).toBeNull()
  })

  it('clears only the saved access token when signing out', () => {
    sessionStorage.setItem('unrelated-preference', 'keep-me')
    writeToken('session-access-token')

    clearToken()

    expect(readToken()).toBeNull()
    expect(sessionStorage.getItem('unrelated-preference')).toBe('keep-me')
  })
})
