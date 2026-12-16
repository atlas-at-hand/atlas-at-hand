// The light or dark look of everything but the map. It follows the device until the reader picks one.

import { useSyncExternalStore } from 'react';

export type Theme = 'light' | 'dark';

/** index.html reads this before the page first shows. */
const CHOICE = 'atlas-at-hand.theme';
const root = document.documentElement;
const device = matchMedia('(prefers-color-scheme: dark)');
const listeners = new Set<() => void>();

function choice(): string | null {
  try {
    return localStorage.getItem(CHOICE);
  } catch {
    return null; // Storage may be off.
  }
}

const current = (): Theme => (root.dataset.theme === 'dark' ? 'dark' : 'light');

function show(theme: Theme): void {
  root.dataset.theme = theme;
  listeners.forEach((listener) => listener());
}

device.addEventListener('change', ({ matches }) => {
  if (choice() === null) show(matches ? 'dark' : 'light');
});

export function chooseTheme(theme: Theme): void {
  try {
    localStorage.setItem(CHOICE, theme);
  } catch {
    // Then the choice lasts until the page closes.
  }
  show(theme);
}

export function useTheme(): Theme {
  return useSyncExternalStore((listener) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  }, current);
}
