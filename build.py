#!/usr/bin/env python3
"""Build the IT Access Dashboard from latest CSVs + PIN in .pin file."""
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

DASH_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE_DIR = "/Users/rothstein/Documents/IT Access Data"
OUT_HTML = os.path.join(DASH_DIR, "index.html")
TEMPLATE = os.path.join(DASH_DIR, "template.html")
PIN_FILE = os.path.join(DASH_DIR, ".pin")

PBKDF2_ITERATIONS = 600_000
SCHEMA_VERSION = 3


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode()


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


def load_pin():
    if not os.path.exists(PIN_FILE):
        print(f"ERROR: PIN file not found: {PIN_FILE}")
        print("Create it with your 6-digit PIN. Example:")
        print(f"  echo '123456' > {PIN_FILE}")
        print("(.pin is gitignored — never commit it.)")
        sys.exit(1)
    with open(PIN_FILE) as f:
        pin = f.read().strip()
    if not re.fullmatch(r"\d{6}", pin):
        print(f"ERROR: .pin must contain exactly 6 digits (got {len(pin)} char(s)).")
        sys.exit(1)
    return pin


def main():
    pin = load_pin()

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

    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, PBKDF2_ITERATIONS, 32)
    ct = AESGCM(key).encrypt(nonce, plaintext, None)

    enc_payload = {
        "version": SCHEMA_VERSION,
        "iterations": PBKDF2_ITERATIONS,
        "salt": b64e(salt),
        "nonce": b64e(nonce),
        "ciphertext": b64e(ct),
    }

    with open(TEMPLATE) as f:
        html = f.read()
    html = html.replace("__ENCRYPTED_PAYLOAD__", json.dumps(enc_payload))

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Built: {OUT_HTML}")
    print(f"Users: {len(users)}  Groups: {len(groups)}  PIN salt regenerated")


if __name__ == "__main__":
    main()
