import { defineConfig, devices } from '@playwright/test';

// Headless Chromium has no GPU. SwiftShader gives the map a software WebGL context.
const SWIFTSHADER = { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] };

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
  },
  // Every test in Chrome. The other browsers and phones run the tour of the app, and Android the touches, which only
  // Chromium can send. Phones and other browsers behave differently enough to break the map where Chrome works.
  projects: [
    { name: 'chrome', use: { ...devices['Desktop Chrome'], launchOptions: SWIFTSHADER }, testIgnore: 'gestures.spec.ts' },
    { name: 'android', use: { ...devices['Pixel 7'], launchOptions: SWIFTSHADER }, testMatch: ['smoke.spec.ts', 'gestures.spec.ts'] },
    { name: 'iphone', use: devices['iPhone 13'], testMatch: 'smoke.spec.ts' },
    { name: 'firefox', use: devices['Desktop Firefox'], testMatch: 'smoke.spec.ts' },
  ],
  webServer: {
    command: 'pnpm build && pnpm preview --port 4173 --strictPort',
    url: 'http://localhost:4173',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
