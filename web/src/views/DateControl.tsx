// The date: a dial for single years, the year itself to type in, and a long slider for big jumps.

import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from 'react';
import { Dial } from '../../../world-at-war/site/dial.js';
import { formatYear, parseYear } from '../chronology';
import { dialSteps, isMultiple, notchOf, positionOf, SLIDER_YEARS, turned, yearAtPosition, yearOfNotch } from '../dial/years';
import { eraLabels, locale, t } from '../i18n';
import { MAX_YEAR, MIN_YEAR } from '../state/mapState';
import { useTheme } from '../state/theme';
import type { WarEntry } from '../wars/wars';

const formatted = (year: number) => formatYear(year, locale, eraLabels);

/** World at War's dial, over the years of the atlas. */
class YearDial extends Dial {
  constructor(canvas: HTMLCanvasElement, onTurn: (year: number) => void) {
    super(canvas, { start: MIN_YEAR, end: MAX_YEAR, steps: dialSteps, format: formatted, onTurn });
    this.setRange(MIN_YEAR, MAX_YEAR);
  }

  override toNumber(year: number) {
    return notchOf(year);
  }

  override toValue(notch: number) {
    return yearOfNotch(notch);
  }

  override isMultiple(notch: number, step: number) {
    return isMultiple(notch, step);
  }
}

interface DateProps {
  id: string;
  label: string;
  year: number;
  /** Their years show as bars inside the dial's rim. */
  wars: WarEntry[] | null;
  onChange: (year: number) => void;
}

function YearWheel({ id, label, year, wars, onChange }: DateProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const dial = useRef<YearDial>(null);
  const latest = useRef({ year, onChange });
  useEffect(() => {
    latest.current = { year, onChange };
  }, [year, onChange]);

  useEffect(() => {
    // The dial listens to its canvas for good, so a canvas only ever gets one.
    const wheel = (dial.current ??= new YearDial(canvas.current!, (to) => {
      // A tap turns nothing, and must not leave the step of a war.
      if (to !== latest.current.year) latest.current.onChange(to);
    }));
    // Fitting the dial sets its height, which changes the box being watched. Done inside the observer, WebKit reports
    // a loop of observers as an error, so it waits for the next frame.
    let frame = 0;
    const size = new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => wheel.resize());
    });
    size.observe(canvas.current!.parentElement!);
    const redraw = () => wheel.draw();
    const contrast = matchMedia('(forced-colors: active)');
    contrast.addEventListener('change', redraw);
    return () => {
      wheel.stop();
      cancelAnimationFrame(frame);
      size.disconnect();
      contrast.removeEventListener('change', redraw);
    };
  }, []);

  const theme = useTheme();
  useEffect(() => dial.current!.draw(), [theme]);

  const placed = useRef(false);
  useEffect(() => {
    // The year on the dial is its own news. Any other comes from elsewhere, and the dial turns to it.
    if (!placed.current || dial.current!.value !== year) dial.current!.setValue(year, { animate: placed.current });
    placed.current = true;
  }, [year]);
  useEffect(() => {
    dial.current!.setBars((wars ?? []).map(({ start, end }) => ({ a: start, b: end ?? MAX_YEAR })));
  }, [wars]);

  return (
    <div className="dial">
      <canvas ref={canvas} id={`${id}-dial`} aria-label={t('dial', { label })} />
    </div>
  );
}

export function DateControl(props: DateProps) {
  const { id, label, year, onChange } = props;
  const text = formatted(year);
  const [draft, setDraft] = useState(text);
  const [invalid, setInvalid] = useState(false);
  useEffect(() => {
    setDraft(text);
    setInvalid(false);
  }, [text]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    try {
      onChange(parseYear(draft));
    } catch {
      setInvalid(true);
    }
  };
  // The keys move by years, whatever the slider's scale.
  const step = (event: KeyboardEvent) => {
    const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 10, PageDown: -10 }[event.key];
    const to = by ? turned(year, by) : event.key === 'Home' ? MIN_YEAR : event.key === 'End' ? MAX_YEAR : null;
    if (to === null) return;
    event.preventDefault();
    if (to !== year) onChange(to);
  };
  return (
    <form className="date" onSubmit={submit}>
      <label htmlFor={id}>{label}</label>
      <YearWheel {...props} />
      <input
        id={id}
        value={draft}
        autoComplete="off"
        aria-invalid={invalid}
        aria-describedby={invalid ? `${id}-error` : undefined}
        onChange={(event) => setDraft(event.target.value)}
      />
      {invalid && (
        <p id={`${id}-error`} className="error">
          {t('dateInvalid')}
        </p>
      )}
      <input
        type="range"
        aria-label={label}
        aria-valuetext={text}
        min={0}
        max={1}
        step="any"
        value={positionOf(year)}
        onKeyDown={step}
        onChange={(event) => onChange(yearAtPosition(Number(event.target.value)))}
      />
      <div className="ticks" aria-hidden="true">
        {SLIDER_YEARS.map((tick) => (
          <span key={tick} style={{ '--at': positionOf(tick) } as React.CSSProperties}>
            {formatted(tick)}
          </span>
        ))}
      </div>
    </form>
  );
}
