"""Simple username/password gate for the Streamlit app.

Credentials are read from st.secrets with an environment-variable fallback
(same pattern as the rest of the config):

    APP_USERNAME       - login name
    APP_PASSWORD_SALT  - hex-encoded random salt
    APP_PASSWORD_HASH  - hex PBKDF2-HMAC-SHA256 of the password (600k iterations)

Only the salted hash is stored — never the password itself. To rotate the
password, run `python auth.py` and copy the printed values into
.streamlit/secrets.toml (local) or .env (Docker).

Scope: this is a single-user gate for a prototype reachable inside a tailnet,
not an identity system — production would use the company IdP (SSO/OIDC).
"""

from __future__ import annotations

import hashlib
import hmac
import os

PBKDF2_ITERATIONS = 600_000


def _setting(name: str) -> str | None:
    """Read a setting from st.secrets, falling back to the environment."""
    try:
        import streamlit as st

        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass  # no secrets file or not running inside Streamlit
    return os.environ.get(name)


def hash_password(password: str, salt: bytes) -> str:
    """Hex PBKDF2-HMAC-SHA256 digest of `password`."""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    ).hex()


def credentials_configured() -> bool:
    """True if all three auth settings are present."""
    return all(
        _setting(k) for k in ("APP_USERNAME", "APP_PASSWORD_SALT", "APP_PASSWORD_HASH")
    )


def verify(username: str, password: str) -> bool:
    """Constant-time check of a login attempt; fails closed if unconfigured."""
    expected_user = _setting("APP_USERNAME")
    salt_hex = _setting("APP_PASSWORD_SALT")
    expected_hash = _setting("APP_PASSWORD_HASH")
    if not (expected_user and salt_hex and expected_hash):
        return False
    user_ok = hmac.compare_digest(username.encode(), expected_user.encode())
    hash_ok = hmac.compare_digest(
        hash_password(password, bytes.fromhex(salt_hex)), expected_hash
    )
    return user_ok and hash_ok


if __name__ == "__main__":
    import getpass
    import secrets as _secrets

    pw = getpass.getpass("New password: ")
    salt = _secrets.token_bytes(16)
    print(f'APP_PASSWORD_SALT = "{salt.hex()}"')
    print(f'APP_PASSWORD_HASH = "{hash_password(pw, salt)}"')
