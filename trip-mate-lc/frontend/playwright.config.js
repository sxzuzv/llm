import { defineConfig } from '@playwright/test'

// 서버(8000)와 프론트(5173)는 먼저 켜 둔다.
export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: 'http://localhost:5173',
  },
})
