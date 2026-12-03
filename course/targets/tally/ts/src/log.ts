/** Request log: one JSON object per request. Ops ship it to the log store, where support staff can read it. */

export type Sink = (line: string) => void;

export class RequestLog {
  records: Record<string, unknown>[] = [];
  _sink: Sink | null;

  constructor(sink: Sink | null = null) {
    this._sink = sink;
  }

  write(fields: Record<string, unknown>): void {
    this.records.push(fields);
    if (this._sink) this._sink(dumps(fields, true));
  }
}

export function stderrSink(line: string): void {
  process.stderr.write(line + "\n");
}

/** JSON text in the shape Python's json.dumps writes it: ", " and ": " separators, non-ASCII escaped. */
export function dumps(value: unknown, sortKeys = false): string {
  if (value === null || value === undefined) return "null";
  if (Array.isArray(value)) return "[" + value.map((v) => dumps(v, sortKeys)).join(", ") + "]";
  if (typeof value === "object") {
    const keys = Object.keys(value);
    if (sortKeys) keys.sort();
    const obj = value as Record<string, unknown>;
    return "{" + keys.map((k) => dumps(k) + ": " + dumps(obj[k], sortKeys)).join(", ") + "}";
  }
  if (typeof value === "string") {
    return JSON.stringify(value).replace(/[^\x00-\x7f]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
  }
  return JSON.stringify(value);
}
