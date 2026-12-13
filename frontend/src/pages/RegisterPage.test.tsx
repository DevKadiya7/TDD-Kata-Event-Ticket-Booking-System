import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import App from '../App'

vi.mock('../features/auth/authApi', () => ({
  getCurrentUser: vi.fn(),
  login: vi.fn(),
  register: vi.fn().mockRejectedValue(
    Object.assign(new Error('An account with this email already exists.'), { status: 409 }),
  ),
}))

function renderRegister() {
  return render(
    <MemoryRouter initialEntries={['/register']}>
      <App />
    </MemoryRouter>,
  )
}

describe('registration page', () => {
  it('shows an accessible account form and a route to sign in', () => {
    renderRegister()

    expect(screen.getByRole('heading', { name: /your next chapter starts here/i })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /name/i })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /email/i })).toBeInTheDocument()
    expect(screen.getByLabelText(/^password$/i)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /sign in/i })).toHaveAttribute('href', '/login')
  })

  it('validates required fields and the minimum password length', async () => {
    const user = userEvent.setup()
    renderRegister()

    await user.type(screen.getByRole('textbox', { name: /name/i }), 'Riya Sharma')
    await user.type(screen.getByRole('textbox', { name: /email/i }), 'riya@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'short')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    expect(await screen.findByText(/at least 8 characters/i)).toBeInTheDocument()
  })

  it('shows a safe duplicate-email response from the backend', async () => {
    const user = userEvent.setup()
    renderRegister()

    await user.type(screen.getByRole('textbox', { name: /name/i }), 'Riya Sharma')
    await user.type(screen.getByRole('textbox', { name: /email/i }), 'riya@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'secure-password')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    expect(await screen.findByText(/an account with this email already exists/i)).toBeInTheDocument()
  })
})
