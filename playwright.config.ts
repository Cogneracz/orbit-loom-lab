import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: 'app.test.ts',
  use: { baseURL: 'http://127.0.0.1:4173' },
  webServer: { command: 'node scripts/serve.mjs', url: 'http://127.0.0.1:4173/healthz', reuseExistingServer: false },
  reporter: process.env.FORGE_TEST_REPORT_DIR
    ? [['list'], ['junit', { outputFile: `${process.env.FORGE_TEST_REPORT_DIR}/browser.xml` }]]
    : 'list',
  workers: process.env.FORGE_TEST_WORKERS
    ? Number(process.env.FORGE_TEST_WORKERS)
    : undefined
});
