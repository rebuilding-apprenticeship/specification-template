// One line per event: `<utc time> <event> key=value key=value`.
//
// The ops dashboard greps these, so don't change the format.
import * as db from "./db.ts";

export const settings = { ECHO: false }; // set ECHO to also print every line as it is written

export function ts(d: Date): string {
  return d.toISOString().replace(/\.\d{3}Z$/, "Z");
}

export function parseTs(s: string): Date {
  return new Date(s);
}

// Same as Python's round(x, 1): nearest, and exact halves go to the even digit.
export function round1(x: number): number {
  const q = x * 4;
  if (Number.isInteger(q) && q % 2 !== 0) {
    const n = Math.floor(x * 10);
    return (n % 2 === 0 ? n : n + 1) / 10;
  }
  return Number(x.toFixed(1));
}

export function f1(x: number): string {
  return round1(x).toFixed(1);
}

export function log(now: Date, event: string, fields: Record<string, string | number>): string {
  let line = ts(now) + " " + event;
  for (const k of Object.keys(fields)) {
    line += " " + k + "=" + fields[k];
  }
  db.log_lines.push(line);
  if (settings.ECHO) console.log(line);
  return line;
}
