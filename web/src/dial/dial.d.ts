// What the atlas uses of World at War's dial. The file is JavaScript, and World at War keeps its
// interface, since its battle sites load it too.
declare module '*/world-at-war/site/dial.js' {
  export interface DialOptions {
    start: number;
    end: number;
    /** How many units the arc shows. */
    visible?: number;
    snap?: 0 | 1;
    /** Added to a bar's end: 1 when bars are inclusive whole units. */
    barEnd?: number;
    keys?: { small: number; big: number };
    steps: (perUnit: number) => { minor: number; major: number | undefined; label: number };
    format: (value: number) => string;
    onTurn: (value: number, how: { scrub: boolean }) => void;
  }

  export class Dial {
    constructor(canvas: HTMLCanvasElement, options: DialOptions);
    readonly value: number;
    toNumber(value: number): number;
    toValue(n: number): number;
    isMultiple(n: number, step: number): boolean;
    setRange(start: number, end: number): void;
    setBars(bars: { a: number; b: number }[]): void;
    setValue(value: number, options?: { animate?: boolean }): void;
    resize(): void;
    stop(): void;
    draw(): void;
  }
}
