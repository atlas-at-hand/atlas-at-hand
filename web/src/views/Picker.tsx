// A list to choose from: a field that opens it as a dropdown and filters it by what is typed, ignoring case and
// accents as World at War's own dropdowns do.

import { type KeyboardEvent, useEffect, useId, useMemo, useRef, useState } from 'react';
import { foldText } from '../../../world-at-war/site/combobox.js';
import { locale, t } from '../i18n';

export interface PickerOption {
  key: string;
  text: string;
  /** A second line, such as years. Typing finds words in it too. */
  detail?: string;
  /** The one being shown, such as the stage on the map. */
  current?: boolean;
}

interface PickerProps {
  label: string;
  placeholder: string;
  options: readonly PickerOption[];
  onPick: (option: PickerOption) => void;
  /** Shown in the list when it has nothing at all, as opposed to nothing that matches. */
  empty?: string;
  testId?: string;
}

/** The options whose text or detail contains the query. */
export function matching(options: readonly PickerOption[], query: string): PickerOption[] {
  const wanted = foldText(query.trim(), locale);
  if (!wanted) return [...options];
  return options.filter(({ text, detail }) => foldText(detail ? `${text} ${detail}` : text, locale).includes(wanted));
}

export function Picker({ label, placeholder, options, onPick, empty, testId }: PickerProps) {
  const id = useId();
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const shown = useMemo(() => matching(options, query), [options, query]);

  useEffect(() => setActive(-1), [shown]);
  useEffect(() => {
    if (active >= 0) list.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: 'nearest' });
  }, [active]);
  // The list opens at the one being shown.
  useEffect(() => {
    if (open) list.current?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [open]);

  const pick = (option: PickerOption) => {
    setQuery('');
    setOpen(false);
    input.current?.blur();
    onPick(option);
  };
  const keys = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      if (!open) setQuery('');
      setOpen(false);
      return;
    }
    if (event.key === 'Enter') {
      event.preventDefault();
      // With text typed, Enter takes the first match, as a search would.
      const option = shown[active] ?? (query.trim() ? shown[0] : undefined);
      if (option) pick(option);
      else setOpen(true);
      return;
    }
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    event.preventDefault();
    if (!open) {
      setOpen(true);
      return;
    }
    if (shown.length === 0) return;
    const step = event.key === 'ArrowDown' ? 1 : -1;
    setActive((now) => (now + step + shown.length) % shown.length);
  };

  const listId = `${id}-list`;
  const optionId = (i: number) => `${id}-${i}`;
  return (
    <div
      className="picker"
      data-testid={testId}
      onBlur={(event) => !event.currentTarget.contains(event.relatedTarget) && setOpen(false)}
    >
      <label htmlFor={id}>{label}</label>
      <div className="picker-field">
        <input
          ref={input}
          id={id}
          role="combobox"
          autoComplete="off"
          spellCheck={false}
          value={query}
          placeholder={placeholder}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open && active >= 0 ? optionId(active) : undefined}
          onClick={() => setOpen(true)}
          onKeyDown={keys}
          onChange={(event) => { setQuery(event.target.value); setOpen(true); }}
        />
        <button
          type="button"
          tabIndex={-1}
          aria-label={t(open ? 'pickerHide' : 'pickerShow')}
          aria-controls={listId}
          aria-expanded={open}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => { setOpen(!open); input.current?.focus(); }}
        />
      </div>
      {open && (
        // Pressing on the list leaves the field in focus, so that the list stays until the click.
        <div ref={list} id={listId} role="listbox" aria-label={label} className="found" onMouseDown={(event) => event.preventDefault()}>
          {shown.length === 0 && <p className="hint">{options.length === 0 && empty ? empty : t('pickerNothing')}</p>}
          {shown.map((option, i) => (
            <div
              key={option.key}
              id={optionId(i)}
              data-index={i}
              role="option"
              aria-selected={i === active}
              aria-current={option.current || undefined}
              onClick={() => pick(option)}
            >
              {option.text}
              {option.detail && <span className="meta">{option.detail}</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
