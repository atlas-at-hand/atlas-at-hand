// What the atlas uses of World at War's dial and colours. The files are JavaScript, and World at War
// keeps their interface, since its battle sites load them too.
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

declare module '*/world-at-war/site/combobox.js' {
  /** Text as World at War's dropdowns compare it: case and accents ignored. */
  export function foldText(text: string, locale: string): string;
}

declare module '*/world-at-war/site/colors.js' {
  /** Lightness, chroma, and hue in degrees. */
  export function hexToOklch(hex: string): [number, number, number];
  export function oklchToHex(lightness: number, chroma: number, hue: number): string;
  /** The dark twin of a state's colour. */
  export function darkFill(hex: string): string;
  /** For a state outside the war in view. */
  export function mutedFill(hex: string, dark: boolean): string;
}
