import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import DB
from ..security import current_user, hash_password, make_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Credentials(BaseModel):
    email: str
    password: str
    name: str = ""


def _out(row) -> dict:
    return {"id": row["id"], "email": row["email"], "name": row["name"]}


@router.post("/register")
def register(body: Credentials, db: sqlite3.Connection = DB):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Please enter a valid email address.")
    if len(body.password) < 8:
        raise HTTPException(422, "Your password needs at least 8 characters.")
    if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise HTTPException(409, "An account with this email already exists. Try signing in.")
    cur = db.execute(
        "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
        (email, body.name.strip()[:80], hash_password(body.password)),
    )
    row = db.execute("SELECT id, email, name FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"token": make_token(row["id"]), "user": _out(row)}


@router.post("/login")
def login(body: Credentials, db: sqlite3.Connection = DB):
    row = db.execute("SELECT * FROM users WHERE email = ?", (body.email.strip().lower(),)).fetchone()
    # same message for unknown email and wrong password, so accounts cannot be probed
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "That email and password do not match.")
    return {"token": make_token(row["id"]), "user": _out(row)}


@router.get("/me")
def me(user=Depends(current_user)):
    return user
