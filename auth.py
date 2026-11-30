import os
import json
import hmac
import hashlib
import secrets
import sqlite3
import getpass

from datetime import datetime, timezone, timedelta
from contextlib import contextmanager

from config import STATE_DIR


# ==================================================
# AUTHENTICATION CONFIGURATION
# ==================================================

AUTH_DIR = STATE_DIR / "auth"
AUTH_DB = AUTH_DIR / "auth.db"

HASH_ITERATIONS = 600000
MIN_PASSWORD_LENGTH = 12
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 5
SESSION_HOURS = 8


# ==================================================
# ROLE PERMISSIONS
# ==================================================

ROLE_PERMISSIONS = {
    "owner": [
        "view_personal",
        "view_demo",
        "approve_personal",
        "approve_demo",
        "manage_memory",
        "manage_access",
        "manage_password"
    ],
    "professor": [
        "view_professor",
        "approve_professor",
        "manage_professor_memory",
        "view_professor_preview"
    ],
    "demo": [
        "view_demo"
    ]
}


# ==================================================
# TIME HELPERS
# ==================================================

def now():

    return datetime.now(timezone.utc)


def timestamp():

    return now().isoformat()


# ==================================================
# DATABASE CONNECTION
# ==================================================

@contextmanager
def connect_auth():

    AUTH_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(AUTH_DB)

    connection.row_factory = sqlite3.Row

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                expires_at TEXT,
                failed_attempts INTEGER DEFAULT 0,
                locked_until TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)

        connection.commit()

        yield connection

    finally:

        connection.close()


# ==================================================
# PASSWORD SECURITY
# ==================================================

def validate_password(password):

    if not isinstance(password, str):

        raise ValueError(
            "Invalid password."
        )

    if len(password) < MIN_PASSWORD_LENGTH:

        raise ValueError(
            "Password must contain at least "
            f"{MIN_PASSWORD_LENGTH} characters."
        )

    if len(password) > 256:

        raise ValueError(
            "Password is too long."
        )


def hash_password(password, salt=None):

    validate_password(password)

    if salt is None:

        salt = secrets.token_hex(32)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return password_hash, salt


def verify_password(
    password,
    stored_hash,
    salt
):

    try:

        calculated_hash, _ = hash_password(
            password,
            salt
        )

        return hmac.compare_digest(
            calculated_hash,
            stored_hash
        )

    except (ValueError, TypeError):

        return False


def hash_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ==================================================
# OWNER ACCOUNT SETUP
# ==================================================

def owner_exists():

    with connect_auth() as connection:

        account = connection.execute("""
            SELECT username
            FROM accounts
            WHERE role = 'owner'
            LIMIT 1
        """).fetchone()

    return account is not None


def initialize_owner(password):

    password_hash, salt = hash_password(
        password
    )

    with connect_auth() as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            existing = connection.execute("""
                SELECT username
                FROM accounts
                WHERE role = 'owner'
            """).fetchone()

            if existing:

                raise ValueError(
                    "Owner account already exists."
                )

            connection.execute("""
                INSERT INTO accounts (
                    username,
                    password_hash,
                    salt,
                    role,
                    active,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                "owner",
                password_hash,
                salt,
                "owner",
                1,
                timestamp()
            ))

    return {
        "status": "created",
        "username": "owner",
        "role": "owner"
    }


# ==================================================
# ACCOUNT STATUS VALIDATION
# ==================================================

def account_available(account):

    if account is None:

        return False

    if not account["active"]:

        return False

    if account["expires_at"]:

        expiration = datetime.fromisoformat(
            account["expires_at"]
        )

        if now() >= expiration:

            return False

    return True


# ==================================================
# LOGIN AND SESSION CREATION
# ==================================================

def login(username, password):

    failure = {
        "status": "denied",
        "message": (
            "Invalid credentials or "
            "account unavailable."
        )
    }

    if not isinstance(username, str):

        return failure

    username = username.strip().lower()

    if not isinstance(password, str):

        return failure

    with connect_auth() as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            account = connection.execute("""
                SELECT *
                FROM accounts
                WHERE username = ?
            """, (username,)).fetchone()

            if not account_available(account):

                return failure

            if account["locked_until"]:

                locked_until = datetime.fromisoformat(
                    account["locked_until"]
                )

                if now() < locked_until:

                    return {
                        "status": "denied",
                        "message": (
                            "Too many login attempts. "
                            "Try again later."
                        )
                    }

                connection.execute("""
                    UPDATE accounts
                    SET failed_attempts = 0,
                        locked_until = NULL
                    WHERE username = ?
                """, (username,))

                attempts = 0

            else:

                attempts = account["failed_attempts"]

            valid = verify_password(
                password,
                account["password_hash"],
                account["salt"]
            )

            if not valid:

                attempts += 1

                locked_until = None

                if attempts >= MAX_LOGIN_ATTEMPTS:

                    locked_until = (
                        now()
                        + timedelta(
                            minutes=LOCKOUT_MINUTES
                        )
                    ).isoformat()

                connection.execute("""
                    UPDATE accounts
                    SET failed_attempts = ?,
                        locked_until = ?
                    WHERE username = ?
                """, (
                    attempts,
                    locked_until,
                    username
                ))

                return failure

            connection.execute("""
                UPDATE accounts
                SET failed_attempts = 0,
                    locked_until = NULL
                WHERE username = ?
            """, (username,))

            token = secrets.token_urlsafe(32)

            expiration = (
                now()
                + timedelta(hours=SESSION_HOURS)
            )

            if account["expires_at"]:

                expiration = min(
                    expiration,
                    datetime.fromisoformat(
                        account["expires_at"]
                    )
                )

            connection.execute("""
                INSERT INTO sessions
                VALUES (?, ?, ?, ?)
            """, (
                hash_token(token),
                username,
                timestamp(),
                expiration.isoformat()
            ))

            return {
                "status": "authenticated",
                "username": username,
                "role": account["role"],
                "session_token": token,
                "expires_at": expiration.isoformat()
            }


# ==================================================
# SESSION VALIDATION
# ==================================================

def validate_session(token):

    if not isinstance(token, str):

        return None

    if not token:

        return None

    with connect_auth() as connection:

        session = connection.execute("""
            SELECT
                sessions.username,
                sessions.expires_at AS session_expiry,
                accounts.role,
                accounts.active,
                accounts.expires_at
            FROM sessions
            JOIN accounts
            ON sessions.username = accounts.username
            WHERE sessions.token_hash = ?
        """, (
            hash_token(token),
        )).fetchone()

    if session is None:

        return None

    if not account_available(session):

        return None

    if now() >= datetime.fromisoformat(
        session["session_expiry"]
    ):

        return None

    return {
        "username": session["username"],
        "role": session["role"],
        "permissions": list(
            ROLE_PERMISSIONS.get(
                session["role"],
                []
            )
        )
    }


# ==================================================
# PERMISSION CHECKING
# ==================================================

def has_permission(token, permission):

    session = validate_session(token)

    if session is None:

        return False

    return permission in session["permissions"]


def require_permission(token, permission):

    if not has_permission(token, permission):

        raise PermissionError(
            "Access denied."
        )


# ==================================================
# PROFESSOR ACCESS CREATION
# ==================================================

def create_professor_access(
    owner_token,
    password,
    valid_days=15
):

    require_permission(
        owner_token,
        "manage_access"
    )

    if (
        isinstance(valid_days, bool)
        or not isinstance(valid_days, int)
        or not 1 <= valid_days <= 30
    ):

        raise ValueError(
            "Access duration must be "
            "between 1 and 30 days."
        )

    password_hash, salt = hash_password(
        password
    )

    expires_at = (
        now()
        + timedelta(days=valid_days)
    ).isoformat()

    with connect_auth() as connection:

        with connection:

            # Invalidate previous professor sessions

            connection.execute("""
                DELETE FROM sessions
                WHERE username = 'professor'
            """)

            connection.execute("""
                INSERT INTO accounts (
                    username,
                    password_hash,
                    salt,
                    role,
                    active,
                    created_at,
                    expires_at,
                    failed_attempts,
                    locked_until
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(username)
                DO UPDATE SET
                    password_hash = excluded.password_hash,
                    salt = excluded.salt,
                    active = 1,
                    created_at = excluded.created_at,
                    expires_at = excluded.expires_at,
                    failed_attempts = 0,
                    locked_until = NULL
            """, (
                "professor",
                password_hash,
                salt,
                "professor",
                1,
                timestamp(),
                expires_at,
                0,
                None
            ))

    return {
        "status": "created",
        "username": "professor",
        "role": "professor",
        "expires_at": expires_at,
        "permissions": ROLE_PERMISSIONS["professor"]
    }


# ==================================================
# REVOKE PROFESSOR ACCESS
# ==================================================

def revoke_professor_access(owner_token):

    require_permission(
        owner_token,
        "manage_access"
    )

    with connect_auth() as connection:

        with connection:

            result = connection.execute("""
                UPDATE accounts
                SET active = 0
                WHERE username = 'professor'
            """)

            connection.execute("""
                DELETE FROM sessions
                WHERE username = 'professor'
            """)

    return {
        "status": (
            "revoked"
            if result.rowcount
            else "not found"
        ),
        "username": "professor"
    }


# ==================================================
# VIEW ACCOUNT STATUS
# ==================================================

def list_accounts(owner_token):

    require_permission(
        owner_token,
        "manage_access"
    )

    with connect_auth() as connection:

        accounts = connection.execute("""
            SELECT
                username,
                role,
                active,
                created_at,
                expires_at
            FROM accounts
        """).fetchall()

    return [
        dict(account)
        for account in accounts
    ]


# ==================================================
# CHANGE OWNER PASSWORD
# ==================================================

def change_owner_password(
    owner_token,
    old_password,
    new_password
):

    require_permission(
        owner_token,
        "manage_password"
    )

    new_hash, new_salt = hash_password(
        new_password
    )

    with connect_auth() as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            account = connection.execute("""
                SELECT *
                FROM accounts
                WHERE username = 'owner'
            """).fetchone()

            if not verify_password(
                old_password,
                account["password_hash"],
                account["salt"]
            ):

                return {
                    "status": "denied",
                    "message": "Incorrect password."
                }

            connection.execute("""
                UPDATE accounts
                SET password_hash = ?,
                    salt = ?
                WHERE username = 'owner'
            """, (
                new_hash,
                new_salt
            ))

            # Invalidate existing owner sessions

            connection.execute("""
                DELETE FROM sessions
                WHERE username = 'owner'
            """)

    return {
        "status": "updated",
        "message": "Please log in again."
    }


# ==================================================
# LOGOUT
# ==================================================

def logout(token):

    if isinstance(token, str):

        with connect_auth() as connection:

            with connection:

                connection.execute("""
                    DELETE FROM sessions
                    WHERE token_hash = ?
                """, (
                    hash_token(token),
                ))

    return {
        "status": "logged_out"
    }


# ==================================================
# AUTHORIZE OPERATING MODE
# ==================================================

def authorize_mode(mode, token=None):

    if mode == "demo":

        return True

    if mode == "personal":

        return has_permission(
            token,
            "view_personal"
        )

    if mode == "professor":

        return has_permission(
            token,
            "view_professor"
        )

    return False


# ==================================================
# INITIALIZE AUTHENTICATION DATABASE
# ==================================================

if __name__ == "__main__":

    print("\nAIVA - Secure Access")
    print("-" * 50)

    with connect_auth():
        pass

    print(
        "[SUCCESS] Authentication database initialized."
    )

    print(
        "[SUCCESS] Password hashing enabled."
    )

    print(
        "[SUCCESS] Session management enabled."
    )

    print(
        "[SUCCESS] Role permissions configured."
    )

    print(
        "[SUCCESS] Professor access controls configured."
    )

    print("-" * 50)

    if owner_exists():

        print("Owner account already configured.")

    else:

        print("Owner account setup is pending.")

    print(
        "Authentication module initialized successfully."
    )