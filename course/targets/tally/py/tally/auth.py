"""Bearer tokens map to an owner and a role ('user' or 'admin')."""

from __future__ import annotations

from dataclasses import dataclass

from tally.errors import TallyError

DEV_TOKENS: dict[str, dict[str, str]] = {
    "alice-token": {"owner": "alice", "role": "user"},
    "bob-token": {"owner": "bob", "role": "user"},
    "carol-token": {"owner": "carol", "role": "user"},
    "admin-token": {"owner": "ops", "role": "admin"},
}


@dataclass(frozen=True)
class Principal:
    owner: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def authenticate(headers: dict[str, str], tokens: dict[str, dict[str, str]]) -> Principal:
    value = next((v for k, v in headers.items() if k.lower() == "authorization"), "")
    if not value.startswith("Bearer "):
        raise TallyError(401, "unauthenticated", "send Authorization: Bearer <token>")
    entry = tokens.get(value[len("Bearer "):].strip())
    if entry is None:
        raise TallyError(401, "unauthenticated", "unknown token")
    return Principal(entry["owner"], entry["role"])


def require_owner_or_admin(principal: Principal, owner: str) -> None:
    if not (principal.is_admin or principal.owner == owner):
        raise TallyError(403, "forbidden", "you can only act on your own accounts")
