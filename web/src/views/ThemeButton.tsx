import { t } from '../i18n';
import { chooseTheme, useTheme } from '../state/theme';

/** Shows the moon in the light theme and the sun in the dark one: what a press gives. */
export function ThemeButton() {
  const dark = useTheme() === 'dark';
  const label = t(dark ? 'toLightTheme' : 'toDarkTheme');
  return (
    <button type="button" className="theme" aria-label={label} title={label} onClick={() => chooseTheme(dark ? 'light' : 'dark')}>
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
        {dark ? (
          <>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4" />
          </>
        ) : (
          <path d="M20.9 14.4A9 9 0 0 1 9.6 3.1a9 9 0 1 0 11.3 11.3Z" />
        )}
      </svg>
    </button>
  );
}
