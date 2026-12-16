import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'e2e',
  // Both workers would render in software on the same few cores.
  workers: process.env.CI ? 1 : undefined,
  expect: { timeout: process.env.CI ? 20_000 : 5_000 },
  timeout: process.env.CI ? 60_000 : 30_000,
  use: {
    baseURL: 'http://localhost:4173',
    // What the page did and showed, step by step. CI keeps it for a test that failed.
    trace: process.env.CI ? 'retain-on-failure' : 'off',
    ...devices['Desktop Chrome'],
    // Headless Chromium has no GPU. SwiftShader gives the map a software WebGL context.
    launchOptions: { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] },
  },
  webServer: {
    command: 'pnpm build && pnpm preview --port 4173 --strictPort',
    url: 'http://localhost:4173',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
