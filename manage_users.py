#!/usr/bin/env python3
"""
Manage dashboard user accounts.

Usage:
    python3 manage_users.py add <username> [role] [--password PWD]
    python3 manage_users.py remove <username>
    python3 manage_users.py list
    python3 manage_users.py changepw <username> [--password PWD]

After any change, automatically runs build.py to rebuild index.html.

Roles are free-form strings (e.g. admin, viewer, manager).
Permissions per role will be defined later in the dashboard JS.

users.json is kept LOCAL ONLY (gitignored). It contains plaintext
passwords because the build script needs them to re-wrap the master
key for each user on every rebuild.
"""
import argparse
import json
import os
import secrets
import string
import subprocess
import sys

DASH_DIR = "/Users/rothstein/IT-Dashboard"
USERS_JSON = os.path.join(DASH_DIR, "users.json")
BUILD_SCRIPT = os.path.join(DASH_DIR, "build.py")

ALPHANUM = string.ascii_letters + string.digits


def gen_password(length=16):
    return "".join(secrets.choice(ALPHANUM) for _ in range(length))


def load():
    if os.path.exists(USERS_JSON):
        with open(USERS_JSON) as f:
            return json.load(f)
    return {"users": []}


def save(cfg):
    with open(USERS_JSON, "w") as f:
        json.dump(cfg, f, indent=2)
    os.chmod(USERS_JSON, 0o600)


def find(cfg, username):
    for u in cfg["users"]:
        if u["username"].lower() == username.lower():
            return u
    return None


def cmd_add(args):
    cfg = load()
    if find(cfg, args.username):
        print(f"ERROR: user '{args.username}' already exists. Use changepw to update.")
        sys.exit(1)
    password = args.password or gen_password(16)
    cfg["users"].append({
        "username": args.username,
        "password": password,
        "role": args.role,
    })
    save(cfg)
    print(f"✅ Added user: {args.username} ({args.role})")
    print(f"   Password:    {password}")
    print(f"   ⚠  Give this password to the user securely. It is not recoverable.")
    rebuild()


def cmd_remove(args):
    cfg = load()
    u = find(cfg, args.username)
    if not u:
        print(f"ERROR: user '{args.username}' not found.")
        sys.exit(1)
    cfg["users"] = [x for x in cfg["users"] if x["username"].lower() != args.username.lower()]
    save(cfg)
    print(f"✅ Removed user: {args.username}")
    rebuild()


def cmd_list(args):
    cfg = load()
    if not cfg["users"]:
        print("(no users defined)")
        return
    print(f"{'USERNAME':<20} {'ROLE':<12} PASSWORD")
    print("-" * 60)
    for u in cfg["users"]:
        pwd = u["password"] if args.show_passwords else "********"
        print(f"{u['username']:<20} {u['role']:<12} {pwd}")


def cmd_changepw(args):
    cfg = load()
    u = find(cfg, args.username)
    if not u:
        print(f"ERROR: user '{args.username}' not found.")
        sys.exit(1)
    password = args.password or gen_password(16)
    u["password"] = password
    save(cfg)
    print(f"✅ Password changed for: {args.username}")
    print(f"   New password: {password}")
    rebuild()


def rebuild():
    print("\nRebuilding dashboard...")
    subprocess.run([sys.executable, BUILD_SCRIPT], check=True)


def main():
    p = argparse.ArgumentParser(description="Manage IT Dashboard accounts")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="Add a new user")
    a.add_argument("username")
    a.add_argument("role", nargs="?", default="viewer", help="e.g. admin, viewer, manager")
    a.add_argument("--password", help="Specify password (otherwise random 16-char is generated)")
    a.set_defaults(func=cmd_add)

    r = sub.add_parser("remove", help="Remove a user")
    r.add_argument("username")
    r.set_defaults(func=cmd_remove)

    l = sub.add_parser("list", help="List users")
    l.add_argument("--show-passwords", action="store_true", help="Show plaintext passwords")
    l.set_defaults(func=cmd_list)

    c = sub.add_parser("changepw", help="Change a user's password")
    c.add_argument("username")
    c.add_argument("--password", help="Specify new password (otherwise random is generated)")
    c.set_defaults(func=cmd_changepw)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
