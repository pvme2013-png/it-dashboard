#!/usr/bin/env python3
"""
Build script for IT Access Dashboard (multi-user).

Two build modes:
  - Bootstrap (first run or after `manage_users.py`): uses users.json for
    accounts and master key.
  - Refresh (normal `update.sh` run): preserves accounts from the existing
    index.html; only the data blob is rebuilt from latest CSVs.

This means accounts added via the browser admin panel survive CSV refreshes.
"""
import csv
import glob
import json
import base64
import os
import re
import sys
from hashlib import pbkdf2_hmac

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError:
    print("Installing 'cryptography' package...")
    os.system(f"{sys.executable} -m pip install --user --quiet cryptography")
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

DASH_DIR = "/Users/rothstein/IT-Dashboard"
SOURCE_DIR = "/Users/rothstein/Documents/IT Access Data"
OUT_HTML = os.path.join(DASH_DIR, "index.html")
TEMPLATE = os.path.join(DASH_DIR, "template.html")
USERS_JSON = os.path.join(DASH_DIR, "users.json")

PBKDF2_ITERATIONS = 600_000
SCHEMA_VERSION = 2


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode()


def b64d(s: str) -> bytes:
    return base64.b64decode(s)


def latest_file(patterns):
    matches = []
    for p in patterns:
        matches.extend(glob.glob(os.path.join(SOURCE_DIR, p)))
    if not matches:
        raise FileNotFoundError(f"No files matching {patterns} in {SOURCE_DIR}")
    return max(matches, key=os.path.getmtime)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [{k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()} for row in reader]


def load_users_cfg():
    if not os.path.exists(USERS_JSON):
        return None
    with open(USERS_JSON) as f:
        return json.load(f)


def save_users_cfg(cfg):
    with open(USERS_JSON, "w") as f:
        json.dump(cfg, f, indent=2)
    os.chmod(USERS_JSON, 0o600)


def wrap_master_key(master_key: bytes, password: str):
    salt = os.urandom(16)
    derived = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, 32)
    nonce = os.urandom(12)
    wrapped = AESGCM(derived).encrypt(nonce, master_key, None)
    return {"salt": b64e(salt), "nonce": b64e(nonce), "wrapped_master_key": b64e(wrapped)}


def encrypt_data(master_key: bytes, plaintext: bytes):
    nonce = os.urandom(12)
    ct = AESGCM(master_key).encrypt(nonce, plaintext, None)
    return {"nonce": b64e(nonce), "ciphertext": b64e(ct)}


def extract_existing_accounts():
    """Parse accounts array from the current index.html, if present."""
    if not os.path.exists(OUT_HTML):
        return None
    with open(OUT_HTML) as f:
        html = f.read()
    match = re.search(r"const ENC = (\{.*?\});\s*\n", html, re.DOTALL)
    if not match:
        return None
    try:
        enc = json.loads(match.group(1))
        return enc.get("accounts")
    except Exception:
        return None


def main():
    cfg = load_users_cfg()
    if not cfg or not cfg.get("users"):
        print("ERROR: users.json not found or empty.")
        print(f"Run: python3 {DASH_DIR}/manage_users.py add <username> admin")
        sys.exit(1)

    # Master key lives in users.json so it's stable across rebuilds.
    # If master_key is missing, we must also rebuild accounts from users.json
    # because any existing wrapped keys in index.html can't be reused.
    master_key_was_new = False
    if "master_key" not in cfg:
        cfg["master_key"] = b64e(os.urandom(32))
        save_users_cfg(cfg)
        master_key_was_new = True
        print("Generated new master key (stored in users.json).")
    master_key = b64d(cfg["master_key"])

    # Load CSVs
    users_csv = latest_file(["users_*.csv", "Users*.csv"])
    groups_csv = latest_file(["Groups*.csv", "groups*.csv"])
    print(f"Users CSV:  {os.path.basename(users_csv)}")
    print(f"Groups CSV: {os.path.basename(groups_csv)}")

    users = read_csv(users_csv)
    groups = read_csv(groups_csv)

    payload = {
        "users": users,
        "groups": groups,
        "generated_at": os.popen("date -u +%Y-%m-%dT%H:%M:%SZ").read().strip(),
    }
    plaintext = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    data_block = encrypt_data(master_key, plaintext)

    # Prefer preserving accounts from the current index.html (so browser-added
    # users survive CSV refreshes). Rebuild from users.json if the master key
    # was just generated (existing wrapped keys would be invalid).
    accounts = None if master_key_was_new else extract_existing_accounts()
    if accounts:
        print(f"Preserving {len(accounts)} account(s) from existing index.html.")
    else:
        accounts = []
        for u in cfg["users"]:
            wrapped = wrap_master_key(master_key, u["password"])
            accounts.append({
                "username": u["username"],
                "role": u.get("role", "viewer"),
                **wrapped,
            })
        print(f"Built {len(accounts)} account(s) from users.json.")

    enc_payload = {
        "version": SCHEMA_VERSION,
        "iterations": PBKDF2_ITERATIONS,
        "accounts": accounts,
        "data": data_block,
    }

    with open(TEMPLATE) as f:
        html = f.read()
    html = html.replace("__ENCRYPTED_PAYLOAD__", json.dumps(enc_payload))

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    summary = ", ".join("{} ({})".format(a["username"], a["role"]) for a in accounts)
    print(f"Built: {OUT_HTML}")
    print(f"Users: {len(users)}  Groups: {len(groups)}")
    print(f"Accounts: {summary}")


if __name__ == "__main__":
    main()
