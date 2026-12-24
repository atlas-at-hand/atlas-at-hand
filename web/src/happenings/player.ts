// The clock of a happening. Battles go by in hours and voyages in years, with little to see for long stretches, so the
// clock runs at an even pace from moment to moment rather than over the minutes: each stretch gets time to read its
// text, and a long one a little more. Within a stretch it hurries through the hours in which nobody moves.

import { busy, type Happening, latestNotes, pointAt } from './happenings';

/** Seconds that a stretch between two moments takes at the ordinary speed. */
const [SHORTEST, LONGEST] = [12, 26];
/** Seconds to read a note of the tracks. A stretch of an event in which much is told takes longer; a battle has too many notes to read them all. */
const NOTE = 2;
/** The most of a stretch's time that goes to the hours in which nobody moves. */
const IDLE = 0.2;
export const SPEEDS = [1, 2, 4] as const;

/** The minutes at which the clock changes its pace, those of the moments among them, and the seconds of play at each. */
export interface Course {
  minutes: number[];
  seconds: number[];
}

export function courseOf({ moments, until, kind, ...actors }: Pick<Happening, 'moments' | 'until' | 'kind' | 'units' | 'people'>): Course {
  const ends = moments.map(({ m }) => m);
  if (until > ends.at(-1)!) ends.push(until);
  const even = (ends.at(-1)! - ends[0]!) / (ends.length - 1);
  const action = busy(actors);
  const [minutes, seconds] = [[ends[0]!], [0]];
  for (let i = 1; i < ends.length; i++) {
    const [from, to] = [ends[i - 1]!, ends[i]!];
    const time = Math.min(LONGEST, Math.max(SHORTEST, SHORTEST * Math.sqrt((to - from) / even), kind === 'event' ? latestNotes(actors, to, from).length * NOTE : 0));
    const parts = action.map(([start, end]) => [Math.max(from, start), Math.min(to, end)] as const).filter(([start, end]) => end > start);
    const moving = parts.reduce((sum, [start, end]) => sum + end - start, 0);
    const still = to - from - moving;
    const idle = moving === 0 ? 1 : Math.min(IDLE, still / (to - from));
    let [minute, second] = [from, seconds.at(-1)!];
    const go = (end: number, pace: number) => {
      if (end <= minute) return;
      second += (end - minute) * pace;
      minute = end;
      minutes.push(minute);
      seconds.push(second);
    };
    for (const [start, end] of parts) {
      go(start, (time * idle) / still);
      go(end, (time * (1 - idle)) / moving);
    }
    go(to, (time * idle) / still);
  }
  return { minutes, seconds };
}

/** The value on one side of a course for a value on the other. */
function along(from: readonly number[], to: readonly number[], value: number): number {
  let i = 0;
  while (i < from.length - 2 && from[i + 1]! <= value) i++;
  const part = Math.min(1, Math.max(0, (value - from[i]!) / (from[i + 1]! - from[i]!)));
  return to[i]! + (to[i + 1]! - to[i]!) * part;
}
export const minuteAt = ({ minutes, seconds }: Course, second: number) => along(seconds, minutes, second);
export const secondAt = ({ minutes, seconds }: Course, minute: number) => along(minutes, seconds, minute);

export class Player {
  readonly course: Course;
  readonly length: number;
  minute: number;
  playing = false;
  speed: number = SPEEDS[0];
  private second: number;
  private frame = 0;
  private last = 0;
  private readonly listeners = new Set<() => void>();

  constructor(readonly happening: Happening, moment = 0) {
    this.course = courseOf(happening);
    this.length = this.course.seconds.at(-1)!;
    this.minute = happening.moments[Math.min(moment, happening.moments.length - 1)]!.m;
    this.second = secondAt(this.course, this.minute);
  }

  /** Call back at every change of the time, of playing and of the speed. Returns how to stop. */
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** The number of the moment that the time belongs to. */
  get moment(): number {
    return Math.max(0, pointAt(this.happening.moments, this.minute));
  }

  /** Seconds of play from the first moment. */
  get position(): number {
    return this.second;
  }

  /** Go to a second of the play. */
  seek(second: number): void {
    this.second = Math.min(this.length, Math.max(0, second));
    this.minute = minuteAt(this.course, this.second);
    this.tell();
  }

  /** Go to a moment. */
  goTo(moment: number): void {
    const { m } = this.happening.moments[moment]!;
    this.second = secondAt(this.course, m);
    // Exactly, since the way there and back rounds.
    this.minute = m;
    this.tell();
  }

  setSpeed(speed: number): void {
    this.speed = speed;
    this.tell();
  }

  play(): void {
    if (this.playing) return;
    if (this.second >= this.length) this.goTo(0);
    this.playing = true;
    this.last = performance.now();
    this.frame = requestAnimationFrame(this.step);
    this.tell();
  }

  pause(): void {
    cancelAnimationFrame(this.frame);
    if (!this.playing) return;
    this.playing = false;
    this.tell();
  }

  private readonly step = (now: number) => {
    // A page in the background gets no frames, and goes on from where it was.
    const passed = Math.min(0.1, Math.max(0, now - this.last) / 1000);
    this.last = now;
    this.seek(this.second + passed * this.speed);
    if (this.second >= this.length) this.pause();
    else if (this.playing) this.frame = requestAnimationFrame(this.step);
  };

  private tell(): void {
    for (const listener of [...this.listeners]) listener();
  }
}
