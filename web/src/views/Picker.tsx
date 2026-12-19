// A list to choose from: a field that shows what is chosen, opens the list as a dropdown, and filters it by what is
// typed, ignoring case and accents as World at War's own dropdowns do.

import { Fragment, type KeyboardEvent, type ReactNode, useEffect, useId, useMemo, useRef, useState } from 'react';
import { foldText } from '../../../world-at-war/site/combobox.js';
import { locale, t } from '../i18n';

export interface PickerOption {
  key: string;
  text: string;
  /** A second line, such as years. Typing finds words in it too. */
  detail?: string;
}

export interface PickerGroup {
  /** Shown above the group's options, and typing it finds all of them. None for a list without groups. */
  label?: string;
  options: readonly PickerOption[];
  /** Listed only once something is typed, such as all wars beside those of the year. */
  onlyFound?: boolean;
}

interface PickerProps {
  label: string;
  /** Shown while nothing is chosen, such as "All 31 cities". */
  placeholder: string;
  groups: readonly PickerGroup[];
  /** The key of the option on the map, which the field shows. */
  value?: string | null;
  onPick: (option: PickerOption) => void;
  /** Given, the field has a button that leaves the chosen one. */
  onClear?: () => void;
  /** When the list opens, so that it can load what it lists. */
  onOpen?: () => void;
  /** Shown under the options while the group of onlyFound waits for text. */
  hint?: string;
  /** Hides the label, for a row of fields that the placeholders name. */
  quiet?: boolean;
  testId?: string;
}

/** The most options a list shows at once: typing finds the rest. */
const SHOWN = 150;

/** The groups and their options that match a query, with no group left empty. */
export function matching(groups: readonly PickerGroup[], query: string): PickerGroup[] {
  const wanted = foldText(query.trim(), locale);
  if (!wanted) return groups.filter((group) => !group.onlyFound && group.options.length > 0);
  const has = (text: string | undefined) => text !== undefined && foldText(text, locale).includes(wanted);
  return groups
    .map((group) => (has(group.label) ? group : { ...group, options: group.options.filter(({ text, detail }) => has(text) || has(detail)) }))
    .filter((group) => group.options.length > 0);
}

/** The text with the typed part marked, where case alone differs. Accents make the place hard to find, so then none is. */
function marked(text: string, query: string): ReactNode {
  const wanted = query.trim().toLocaleLowerCase(locale);
  const at = wanted ? text.toLocaleLowerCase(locale).indexOf(wanted) : -1;
  if (at < 0) return text;
  return <>{text.slice(0, at)}<mark>{text.slice(at, at + wanted.length)}</mark>{text.slice(at + wanted.length)}</>;
}

export function Picker({ label, placeholder, groups, value = null, onPick, onClear, onOpen, hint, quiet, testId }: PickerProps) {
  const id = useId();
  // Null while the reader has typed nothing since the list opened: the field shows the chosen one.
  const [query, setQuery] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const chosen = useMemo(() => (value === null ? null : groups.flatMap(({ options }) => options).find(({ key }) => key === value) ?? null), [groups, value]);
  const found = useMemo(() => matching(groups, query ?? ''), [groups, query]);
  const options = useMemo(() => found.flatMap((group) => group.options).slice(0, SHOWN), [found]);
  const more = found.reduce((sum, group) => sum + group.options.length, 0) - options.length;

  useEffect(() => setActive(-1), [found]);
  useEffect(() => {
    if (active >= 0) list.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: 'nearest' });
  }, [active]);
  // The list opens at the chosen one.
  useEffect(() => {
    if (open) list.current?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [open]);

  const show = () => {
    if (open) return;
    setOpen(true);
    onOpen?.();
  };
  const close = () => {
    setOpen(false);
    setQuery(null);
  };
  const pick = (option: PickerOption) => {
    close();
    input.current?.blur();
    onPick(option);
  };
  const keys = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      if (open) event.stopPropagation();
      close();
      return;
    }
    if (event.key === 'Enter') {
      event.preventDefault();
      // With text typed, Enter takes the first match, as a search would.
      const option = options[active] ?? (query?.trim() ? options[0] : undefined);
      if (option) pick(option);
      else show();
      return;
    }
    const moves: Record<string, (now: number) => number> = {
      ArrowDown: (now) => (now + 1) % options.length,
      ArrowUp: (now) => (now <= 0 ? options.length - 1 : now - 1),
      PageDown: (now) => Math.min(options.length - 1, now + 10),
      PageUp: (now) => Math.max(0, now - 10),
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    if (!open) show();
    else if (options.length > 0) setActive(move);
  };

  const listId = `${id}-list`;
  let number = 0;
  return (
    <div
      className={quiet ? 'picker quiet' : 'picker'}
      data-testid={testId}
      onBlur={(event) => !event.currentTarget.contains(event.relatedTarget) && close()}
    >
      <label htmlFor={id}>{label}</label>
      <div className="picker-field">
        <input
          ref={input}
          id={id}
          role="combobox"
          autoComplete="off"
          spellCheck={false}
          value={query ?? chosen?.text ?? ''}
          placeholder={placeholder}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open && active >= 0 ? `${id}-${active}` : undefined}
          onFocus={(event) => event.currentTarget.select()}
          onClick={show}
          onKeyDown={keys}
          onChange={(event) => { setQuery(event.target.value); show(); }}
        />
        {chosen && onClear && (
          <button type="button" className="clear" aria-label={t('pickerClear', { name: chosen.text })} onClick={() => { close(); onClear(); }}>×</button>
        )}
        <button
          type="button"
          className="open"
          tabIndex={-1}
          aria-label={t(open ? 'pickerHide' : 'pickerShow')}
          aria-controls={listId}
          aria-expanded={open}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => { if (open) close(); else show(); input.current?.focus(); }}
        />
      </div>
      {open && (
        // Pressing on the list leaves the field in focus, so that the list stays until the click.
        <div ref={list} id={listId} role="listbox" aria-label={label} className="found" onMouseDown={(event) => event.preventDefault()}>
          {/* With no options at all the list is still loading, which the hint says. */}
          {options.length === 0 && (query?.trim() || !hint) && <p className="hint">{t('pickerNothing')}</p>}
          {found.map((group, g) => {
            const first = number;
            const listed = group.options.slice(0, Math.max(0, SHOWN - first));
            if (listed.length === 0) return null;
            const rows = listed.map((option) => {
              const i = number++;
              return (
                <div
                  key={option.key}
                  id={`${id}-${i}`}
                  data-index={i}
                  role="option"
                  aria-selected={i === active}
                  aria-current={option.key === value || undefined}
                  onClick={() => pick(option)}
                >
                  {marked(option.text, query ?? '')}
                  {option.detail && <span className="meta">{marked(option.detail, query ?? '')}</span>}
                </div>
              );
            });
            return group.label ? (
              <div key={g} role="group" aria-labelledby={`${id}-g${g}`}>
                <h3 id={`${id}-g${g}`}>{group.label}</h3>
                {rows}
              </div>
            ) : <Fragment key={g}>{rows}</Fragment>;
          })}
          {more > 0 && <p className="hint">{t('pickerMore', { count: more.toLocaleString(locale) })}</p>}
          {hint && !query?.trim() && <p className="hint">{hint}</p>}
        </div>
      )}
    </div>
  );
}
