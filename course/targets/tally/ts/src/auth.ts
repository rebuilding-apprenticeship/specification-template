/** Bearer tokens map to an owner and a role ('user' or 'admin'). */

import { TallyError } from "./errors.ts";

export type TokenTable = Record<string, { owner: string; role: string }>;

export const DEV_TOKENS: TokenTable = {
  "alice-token": { owner: "alice", role: "user" },
  "bob-token": { owner: "bob", role: "user" },
  "carol-token": { owner: "carol", role: "user" },
  "admin-token": { owner: "ops", role: "admin" },
};

export class Principal {
  readonly owner: string;
  readonly role: string;

  constructor(owner: string, role: string) {
    this.owner = owner;
    this.role = role;
    Object.freeze(this);
  }

  get isAdmin(): boolean {
    return this.role === "admin";
  }
}

/** Finds a header by name, ignoring case, like an HTTP server would. */
export function headerValue(headers: Record<string, string>, name: string): string | undefined {
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === name) return v;
  }
  return undefined;
}

export function authenticate(headers: Record<string, string>, tokens: TokenTable): Principal {
  const value = headerValue(headers, "authorization") ?? "";
  if (!value.startsWith("Bearer ")) {
    throw new TallyError(401, "unauthenticated", "send Authorization: Bearer <token>");
  }
  const token = value.slice("Bearer ".length).trim();
  const entry = Object.hasOwn(tokens, token) ? tokens[token] : undefined;
  if (entry === undefined) {
    throw new TallyError(401, "unauthenticated", "unknown token");
  }
  return new Principal(entry.owner, entry.role);
}

export function requireOwnerOrAdmin(principal: Principal, owner: unknown): void {
  if (!(principal.isAdmin || principal.owner === owner)) {
    throw new TallyError(403, "forbidden", "you can only act on your own accounts");
  }
}
