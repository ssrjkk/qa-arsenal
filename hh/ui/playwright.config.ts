import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './src',
  webServer: process.env.BASE_URL
    ? undefined
    : {
        command: 'node mock-server.js',
        url: 'http://127.0.0.1:3000/health',
        reuseExistingServer: false,
        timeout: 30000,
      },
  // Unit tests run under vitest, not Playwright.
  testIgnore: ['**/unit/**'],
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: [['html', { outputFolder: 'playwright-report' }], ['list']],
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:3000',
    trace: 'on-first-retry',
    video: 'on-first-retry',
    screenshot: 'only-on-failure',
    actionTimeout: 10000,
    navigationTimeout: 30000,
  },
  projects: process.env.BROWSERS
    ? process.env.BROWSERS.split(',').map((browser) => ({
        name: browser.trim(),
        use: { ...devices[browser.trim() as keyof typeof devices] },
      }))
    : [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  outputDir: 'test-results',
  timeout: 30000,
});
