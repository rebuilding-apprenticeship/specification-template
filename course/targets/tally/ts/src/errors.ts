export class TallyError extends Error {
  /** An error with an HTTP status and a stable machine-readable code. */
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "TallyError";
    this.status = status;
    this.code = code;
  }

  body(): { error: { code: string; message: string } } {
    return { error: { code: this.code, message: this.message } };
  }
}
