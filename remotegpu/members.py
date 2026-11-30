import hashlib
import secrets
import sqlite3
from dataclasses import dataclass

from remotegpu.invites import valid_token


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_token():
    return secrets.token_urlsafe(32)


@dataclass(frozen=True)
class Member:
    id: str
    name: str
    admin: bool


class Members:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS members (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                admin INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS invites (
                ticket_hash TEXT PRIMARY KEY,
                expires INTEGER NOT NULL
            );
        """)

    def add_member(self, name, admin=False):
        key = new_token()
        member = Member(secrets.token_hex(12), name, admin)
        self.db.execute(
            "INSERT INTO members (id, name, key_hash, admin) VALUES (?, ?, ?, ?)",
            (member.id, member.name, digest(key), member.admin),
        )
        return member, key

    def authenticate(self, key):
        if not valid_token(key):
            return None
        row = self.db.execute(
            "SELECT id, name, admin FROM members WHERE key_hash=? AND active=1",
            (digest(key),),
        ).fetchone()
        return Member(row["id"], row["name"], bool(row["admin"])) if row else None

    def active(self):
        rows = self.db.execute(
            "SELECT id, name, admin FROM members WHERE active=1 ORDER BY name, id"
        ).fetchall()
        return [Member(row["id"], row["name"], bool(row["admin"])) for row in rows]
