#!/usr/bin/env python3
"""
Generate a valid HS512 JWT for ONCOKB_TRANSCRIPT_TOKEN.

The token is used by the oncokb service to authenticate against oncokb-transcript.
It must be signed with the same secret as ONCOKB_TRANSCRIPT_JWT_SECRET.

Usage:
    ONCOKB_TRANSCRIPT_JWT_SECRET=<base64-secret> python3 scripts/generate-oncokb-token.py

Or read from .env:
    python3 scripts/generate-oncokb-token.py
"""
import base64, hmac, hashlib, json, os, time

def b64url(data):
    if isinstance(data, str):
        data = data.encode()
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()

def load_secret():
    # Try environment variable first
    secret_b64 = os.environ.get("ONCOKB_TRANSCRIPT_JWT_SECRET")
    if secret_b64:
        return base64.b64decode(secret_b64)

    # Fall back to reading .env file
    env_file = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                if line.startswith("ONCOKB_TRANSCRIPT_JWT_SECRET="):
                    secret_b64 = line.split("=", 1)[1].strip()
                    return base64.b64decode(secret_b64)

    raise ValueError("ONCOKB_TRANSCRIPT_JWT_SECRET not found in environment or .env")

secret = load_secret()

header  = b64url(json.dumps({"alg": "HS512", "typ": "JWT"}, separators=(',', ':')))
payload = b64url(json.dumps({
    "sub": "system",
    "auth": "ROLE_ADMIN",
    "exp": int(time.time()) + (10 * 365 * 24 * 3600),  # 10 years
}, separators=(',', ':')))

signing_input = f"{header}.{payload}".encode()
sig   = hmac.new(secret, signing_input, hashlib.sha512).digest()
token = f"{header}.{payload}.{b64url(sig)}"

print(f"ONCOKB_TRANSCRIPT_TOKEN={token}")
