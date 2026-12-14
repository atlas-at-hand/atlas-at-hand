// A select the reader can filter by typing. An input and a list of options
// stand in for the select, which stays in the page, hidden: it still holds the
// value and fires 'change' when the reader picks, so code that reads it is
// unchanged. Its first option, with an empty value, is the "all" choice: its
// text is the input's placeholder.

/** Text as filtering compares it: case and accents ignored. */
export const foldText = (text, locale) => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase(locale);

/**
 * The groups and options that match a query: an option whose text contains
 * it, or every option of a group whose label contains it. Groups are
 * [{ label, options: [{ value, text }] }]; groups left empty are dropped.
 */
export function matchGroups(groups, query, locale) {
  const q = foldText(query.trim(), locale);
  if (!q) return groups;
  return groups.map((g) => (g.label && foldText(g.label, locale).includes(q)) ? g
    : { ...g, options: g.options.filter((o) => foldText(o.text, locale).includes(q)) })
    .filter((g) => g.options.length);
}

/**
 * Turns `select` into a filterable list. `noMatches` is the text shown when
 * nothing matches. Returns { sync }: call it after setting the select's value
 * from code, so the input shows it.
 */
export function combobox(select, { noMatches, locale }) {
  const id = select.id;
  const all = select.options[0];
  // Options outside any optgroup make one group without a label.
  const options = (els) => els.filter((o) => o !== all).map((o) => ({ value: o.value, text: o.textContent }));
  const optgroups = [...select.querySelectorAll('optgroup')];
  const groups = optgroups.length ? optgroups.map((g) => ({ label: g.label, options: options([...g.children]) }))
    : [{ label: '', options: options([...select.options]) }];

  const input = document.createElement('input');
  Object.assign(input, { type: 'text', id: `${id}Input`, autocomplete: 'off', spellcheck: false, placeholder: all.textContent });
  for (const [k, v] of Object.entries({ role: 'combobox', 'aria-autocomplete': 'list', 'aria-expanded': 'false', 'aria-controls': `${id}List` })) input.setAttribute(k, v);
  const list = document.createElement('div');
  Object.assign(list, { id: `${id}List`, className: 'combo-list', hidden: true });
  list.setAttribute('role', 'listbox');
  list.setAttribute('aria-label', document.querySelector(`label[for="${input.id}"]`)?.textContent || '');
  select.hidden = true;
  select.before(input);
  select.after(list);

  const optionEl = (value, text, n) => {
    const el = document.createElement('div');
    el.id = `${id}Opt${n}`;
    el.setAttribute('role', 'option');
    el.dataset.value = value;
    el.textContent = text;
    return el;
  };
  let n = 0;
  const allEl = optionEl('', all.textContent, n++);
  list.appendChild(allEl);
  const groupEls = groups.map((g, i) => {
    const el = document.createElement('div');
    el.setAttribute('role', 'group');
    if (g.label) {
      const head = document.createElement('div');
      head.className = 'combo-head';
      head.id = `${id}Group${i}`;
      head.setAttribute('role', 'presentation');
      head.textContent = g.label;
      el.setAttribute('aria-labelledby', head.id);
      el.appendChild(head);
    }
    for (const o of g.options) el.appendChild(optionEl(o.value, o.text, n++));
    list.appendChild(el);
    return el;
  });
  const empty = document.createElement('div');
  empty.className = 'combo-empty';
  empty.textContent = noMatches;
  list.appendChild(empty);

  const textOf = (value) => (value ? select.querySelector(`option[value="${CSS.escape(value)}"]`)?.textContent ?? '' : '');
  const visible = () => [...list.querySelectorAll('[role="option"]')].filter((el) => !el.hidden && !el.parentElement.hidden);
  let active = null;
  function setActive(el, scroll = true) {
    active?.classList.remove('active');
    active = el;
    if (el) {
      el.classList.add('active');
      input.setAttribute('aria-activedescendant', el.id);
      if (scroll) el.scrollIntoView({ block: 'nearest' });
    } else input.removeAttribute('aria-activedescendant');
  }
  /** Shows only the options matching `query`; '' shows them all. */
  function filterList(query) {
    const shown = matchGroups(groups, query, locale);
    const keep = new Set(shown.flatMap((g) => g.options.map((o) => o.value)));
    for (const groupEl of groupEls) {
      const els = [...groupEl.querySelectorAll('[role="option"]')];
      for (const el of els) el.hidden = !keep.has(el.dataset.value);
      groupEl.hidden = els.every((el) => el.hidden);
    }
    allEl.hidden = !!query.trim();
    empty.hidden = !!keep.size || !query.trim();
  }
  /**
   * Shows the options matching what the reader `typed`, and marks the first;
   * with nothing typed, shows them all and marks the current value. A box
   * the reader has emptied marks the "all" choice.
   */
  function open(typed = null) {
    const query = typed ?? '';
    filterList(query);
    list.hidden = false;
    input.setAttribute('aria-expanded', 'true');
    for (const el of list.querySelectorAll('[aria-selected]')) el.removeAttribute('aria-selected');
    const current = list.querySelector(`[role="option"][data-value="${CSS.escape(select.value)}"]`);
    current?.setAttribute('aria-selected', 'true');
    setActive(typed === null ? current : visible()[0] || null);
  }
  function close() {
    list.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    setActive(null);
  }
  function sync() { input.value = textOf(select.value); }
  function pick(value) {
    close();
    if (value !== select.value) {
      select.value = value;
      select.dispatchEvent(new Event('change', { bubbles: true }));
    }
    sync();
  }

  input.addEventListener('focus', () => input.select());
  // Opening selects the text, so typing replaces it; the browser may move the
  // caret after the click, hence the timeout.
  input.addEventListener('click', () => { if (list.hidden) { open(); setTimeout(() => input.select()); } });
  input.addEventListener('input', () => open(input.value));
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (list.hidden) { open(); return; }
      if (e.altKey) { if (e.key === 'ArrowUp') close(); return; }
      const items = visible();
      const i = items.indexOf(active);
      setActive(items[e.key === 'ArrowDown' ? Math.min(items.length - 1, i + 1) : Math.max(0, i - 1)] || null);
    } else if (e.key === 'PageDown' || e.key === 'PageUp') {
      if (list.hidden) return;
      e.preventDefault();
      const items = visible();
      const i = Math.max(0, items.indexOf(active)) + (e.key === 'PageDown' ? 10 : -10);
      setActive(items[Math.max(0, Math.min(items.length - 1, i))] || null);
    } else if (e.key === 'Enter') {
      if (!list.hidden && active) { e.preventDefault(); pick(active.dataset.value); }
      else if (!input.value.trim()) { e.preventDefault(); pick(''); }
    } else if (e.key === 'Escape') {
      if (!list.hidden) e.preventDefault();
      close(); sync(); input.select();
    }
  });
  // Clearing the box and leaving it shows every country; anything else typed
  // but not picked is dropped.
  input.addEventListener('blur', () => { if (!input.value.trim()) pick(''); else { close(); sync(); } });
  // Keep the focus in the input while an option is clicked.
  list.addEventListener('mousedown', (e) => e.preventDefault());
  list.addEventListener('click', (e) => {
    const el = e.target.closest('[role="option"]');
    if (el) pick(el.dataset.value);
  });
  list.addEventListener('mousemove', (e) => {
    const el = e.target.closest('[role="option"]');
    if (el && el !== active) setActive(el, false);
  });

  sync();
  return { sync };
}
