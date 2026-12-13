import { resolve } from 'node:path'
import { loadConfigFromFile } from 'vite'
import { afterEach, describe, expect, it } from 'vitest'

const originalApiBaseUrl = process.env.VITE_API_BASE_URL

afterEach(() => {
  if (originalApiBaseUrl === undefined) {
    delete process.env.VITE_API_BASE_URL
  } else {
    process.env.VITE_API_BASE_URL = originalApiBaseUrl
  }
})

async function loadDevelopmentConfig() {
  const result = await loadConfigFromFile(
    { command: 'serve', mode: 'test' },
    resolve(process.cwd(), 'vite.config.ts'),
    process.cwd(),
  )

  if (!result) {
    throw new Error('Vite configuration could not be loaded')
  }

  return result.config
}

describe('Vite API development proxy', () => {
  it('routes local API requests to the backend by default', async () => {
    delete process.env.VITE_API_BASE_URL

    const config = await loadDevelopmentConfig()

    expect(config.server?.proxy).toMatchObject({
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    })
  })

  it('uses the optional API base URL override as the proxy target', async () => {
    process.env.VITE_API_BASE_URL = 'https://api.example.test'

    const config = await loadDevelopmentConfig()

    expect(config.server?.proxy).toMatchObject({
      '/api': {
        target: 'https://api.example.test',
        changeOrigin: true,
      },
    })
  })
})
