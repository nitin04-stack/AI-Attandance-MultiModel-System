import os
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from pwdlib import PasswordHash


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


SECRET_KEY = os.getenv("JWT_SECRET_KEY")

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 60


if not SECRET_KEY or len(SECRET_KEY) < 64:

    raise RuntimeError(
        "Valid JWT_SECRET_KEY is required in .env"
    )


password_hash = PasswordHash.recommended()


# ==========================================
# Password Hashing
# ==========================================

def hash_password(password: str):

    return password_hash.hash(password)


# ==========================================
# Password Verification
# ==========================================

def verify_password(
    plain_password: str,
    hashed_password: str
):

    return password_hash.verify(
        plain_password,
        hashed_password
    )


# ==========================================
# Generate JWT Access Token
# ==========================================

def create_access_token(user_id: int):

    now = datetime.now(timezone.utc)

    payload = {

        "sub": str(user_id),

        "iat": now,

        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),

        "type": "access"
    }

    return jwt.encode(

        payload,

        SECRET_KEY,

        algorithm=ALGORITHM
    )


# ==========================================
# Decode and Verify JWT
# ==========================================

def decode_access_token(token: str):

    try:

        payload = jwt.decode(

            token,

            SECRET_KEY,

            algorithms=[ALGORITHM],

            options={
                "require": [
                    "sub",
                    "iat",
                    "exp"
                ]
            }
        )

        if payload.get("type") != "access":

            return None

        return payload

    except jwt.InvalidTokenError:

        return None