# IT Access Dashboard — User Manual

**A plain-English guide to the encrypted M365 access dashboard for ALCOD church IT admin.**

---

## What is this app?

The IT Access Dashboard is Rothstein's quick-look, phone-friendly view of every user account and every group in the Abundant Life Church of Deliverance Microsoft 365 tenant. It answers questions like:

- "Does Sister so-and-so have an M365 account yet?"
- "Who's in the Helps Ministry Leaders group?"
- "Which accounts have a Business Standard license?"
- "Have I actually issued this account to the person, or is it just provisioned?"

It's a **single static HTML file** (`index.html`) that holds AES-encrypted data. On sign-in, your password unlocks a master key that decrypts the data blob. If someone downloads the file from Cloudflare Pages without your password, they see encrypted bytes and nothing else.

**Live URL:** `https://it-dashboard-bcf.pages.dev`

This app is for:

- **You (Rothstein)** — the primary user, checking M365 state from your phone during a meeting or on the go
- **Other ministry leaders you've issued accounts to** — with viewer or manager permissions if you decide to grant those
- **A future church IT admin** — someone taking over this system if you're not available (the "successor" audience)

There is no ongoing hosting cost, no cloud database, no server. The dashboard is a single encrypted file on Cloudflare Pages (free tier), and every browser decrypts it locally in memory. No PII ever leaves the browser.

---

## Getting started

### 1. Open the dashboard

In any browser — mobile, tablet, or desktop:

```
https://it-dashboard-bcf.pages.dev
```

The first thing you see is a `🔒 IT Access Dashboard` sign-in screen with two fields — username and password.

### 2. Sign in

Type your username and password. Click **Sign In**.

- **Correct credentials** → the dashboard loads
- **Wrong password / wrong username** → red "Incorrect credentials" error
- **First time on this device** → you'll type your credentials fresh. There's no "remember me" — this is deliberate for a security-sensitive tool.

If you don't have credentials, one of two things needs to happen:

1. You had them but forgot → an existing admin needs to reset your password via the Admin tab
2. You've never had an account → an existing admin needs to create one for you via the Admin tab

The **very first admin account** is created via the command-line tool `manage_users.py` (see [Bootstrapping the first admin](#bootstrapping-the-first-admin) below). After that, every new user is created inside the dashboard itself.

### 3. What you'll see after sign-in

- **Header** — "IT Access Dashboard", your user badge (username + role), Sign Out button
- **Stats bar** — headline numbers (total users, total groups, licenses in use, etc.)
- **Three tabs** — Users, Groups, Admin (the Admin tab only appears if your role is admin)
- **Toolbar per tab** — search, filters, export/import controls
- **Data table** — the actual list. On phones, it converts to a card view automatically.

---

## Everyday tasks — Users tab

The Users tab shows every M365 user account in the tenant.

### Searching for someone

Type any part of a name, email, department, or phone number in the search bar. The list filters instantly. Partial matches work — "sm" finds Smith, Smitty, Smiles.

### Filtering by license

The **license filter** dropdown lets you show only users with (or without) a specific M365 license — Business Basic, Business Standard, Business Premium, F1 (Frontline), etc. Useful for auditing "who has full Business Standard vs who's on Basic."

### Filtering by "account issued"

Every user row has an **Account issued** checkbox. This is your personal tracking — did you actually hand off the credentials to this person, or is the account just sitting there provisioned?

The **issued filter** dropdown lets you show only:

- **Issued** — accounts you've already handed off
- **Not issued** — accounts you provisioned but haven't given credentials to
- **All** — no filter

### Marking an account issued

Tap the checkbox on the user's row. Done.

**Important:** the checkbox state is saved to your browser's **localStorage** — it's per-device. If you check something off on your phone, your laptop won't know unless you export + import (see below).

### Syncing tracking across devices

If you use the dashboard on both your phone AND your laptop, sync the checkboxes with these two buttons in the Users toolbar:

- **Export tracking** — downloads a JSON file (`it-tracking-YYYY-MM-DD.json`) with every checkbox state
- **Import tracking** — upload that JSON on another device to restore the checkmarks

Recommended flow: whenever you make significant tracking changes on your phone, export → email or AirDrop to your laptop → import there.

---

## Everyday tasks — Groups tab

The Groups tab shows every M365 group in the tenant (security groups + distribution lists + Microsoft 365 groups).

### Searching for a group

Same as Users — type any part of the group name, email, or description. Filters instantly.

### Filtering by privacy

The **privacy filter** dropdown shows only Public or Private groups. Useful for auditing which groups can be joined without a request.

### What you can see per group

Depends on how the CSV was exported. Typically:

- Group display name + email
- Description
- Privacy (public / private)
- Member count
- Group type (security / M365 / distribution)

The Groups tab does NOT let you edit membership — this is a read-only view. For actual group changes, use the Microsoft 365 admin center at `admin.microsoft.com`.

---

## The Admin tab (admin role only)

If your role is **admin**, a third tab appears labeled Admin. Here you can:

- **Add a new user** — type their username, pick a role (admin / manager / viewer), set a starting password
- **Reset a user's password** — pick their username, set a new password
- **Change a user's role** — promote a viewer to manager, or demote back
- **Delete a user** — permanently removes their account

### How adding a user works under the hood

Rather than storing every account in a shared database, every user gets their own **PBKDF2-derived key** from their password (600,000 iterations of SHA-256). Their password-derived key **wraps** the same shared master AES key. The master key encrypts the actual data.

**What this means practically:**

- Adding or removing a user doesn't disturb anyone else's ability to log in
- Nobody's password is ever stored on the server — only the wrapped master key
- Losing every admin means the master key is gone forever (see [The `users.json` backup](#the-usersjson-backup))

### After using the Admin tab

Any change in the Admin tab produces a **new `index.html` file** — the dashboard doesn't have a backend to push to. The download happens automatically:

1. You add/remove/reset a user in the Admin tab
2. Your browser downloads a new `index.html`
3. **YOU** move that file into the local repo (`~/Documents/Projects/it-dashboard/`), overwriting the existing `index.html`
4. Commit + push via GitHub Desktop (or the terminal)
5. Cloudflare Pages auto-deploys within ~30 seconds
6. The new user can sign in from the live URL

If you skip step 3, the user account exists only in your browser session. Close the tab and it's gone.

---

## Refreshing the M365 data

The CSV data behind the dashboard needs to be regenerated whenever you want fresh user/group info. Here's the flow:

### 1. Export CSVs from Microsoft 365

Log in to the Microsoft 365 admin center → Users → Active users → **Export users**. Same for Groups. Save them to `~/Documents/IT Access Data/` with timestamped names like `users_2026-08-01.csv` and `groups_2026-08-01.csv`.

### 2. Run the rebuild

In Terminal:

```
cd ~/Documents/Projects/it-dashboard
./update.sh
```

The `update.sh` script does:

1. Runs `build.py` — reads the latest CSVs from `~/Documents/IT Access Data/`, preserves account definitions from the current `index.html` (so your admin accounts don't get wiped), and rebuilds `index.html` with the new data encrypted inside
2. Opens the fresh `index.html` in your default browser so you can sanity-check it

### 3. Commit + push

Via GitHub Desktop or terminal:

```
git add index.html
git commit -m "Refresh M365 data 2026-08-01"
git push
```

Cloudflare Pages auto-deploys within ~30 seconds. Everyone on the live URL sees the new data on their next reload.

---

## The `users.json` backup

`users.json` is a local-only file that holds the master AES key + a mapping of every username to their derived key. This file is **gitignored** — it never gets committed. It lives at `~/Documents/Projects/it-dashboard/users.json`.

### Why it matters

If you ever lose this file:

- You can still sign in with existing accounts (their derived keys are in `index.html`)
- But you can NOT add new users because the admin add-user flow needs the master key to wrap the new user's password against
- And you can NOT rebuild the dashboard because `build.py` needs the master key to re-encrypt the data blob

**Loss recovery path:** if `users.json` is truly gone, the only way forward is to **bootstrap a fresh admin** via `manage_users.py`, which creates a new master key. Every existing user account then becomes unusable — they'd need to be added back.

### Backup strategy

- Copy `users.json` to a password manager (1Password Families, per the succession folder)
- Also keep a copy on an external drive
- Do NOT store it in cloud sync (iCloud Drive, Google Drive, Dropbox) — it's plaintext credentials

Rothstein's rule: `users.json` gets backed up whenever you add or reset a user.

---

## Bootstrapping the first admin

If this is a brand-new install (or you've lost `users.json` and are starting over):

```
cd ~/Documents/Projects/it-dashboard
python3 manage_users.py
```

The CLI walks you through creating an admin account — username, password, role. It writes both `users.json` and updates `index.html` with the new admin. After that, do NOT use the CLI again — every user after that gets added through the browser Admin tab.

---

## Role permissions

There are three roles: **admin**, **manager**, **viewer**. Right now (as of the last audit), the role definitions are stubbed in `ROLE_PERMISSIONS` inside `template.html` — every role can see everything. If you want to change that (e.g., "viewers can see Users but not Groups"):

1. Edit `ROLE_PERMISSIONS` in `template.html` (NOT `index.html` — always edit the template)
2. Run `./update.sh` to rebuild
3. Commit + push

Rothstein flagged this as a "later" task — currently the app is single-user in practice.

---

## Publishing / auto-deploy

Every push to `main` on the GitHub repo (`pvme2013-png/it-dashboard`) triggers Cloudflare Pages to rebuild and serve the new version at `it-dashboard-bcf.pages.dev`. Total round-trip: git push → live in ~30 seconds.

There is no build step Cloudflare runs — it just serves whatever is at the repo root. That's why `index.html` has to be already-built before you commit.

The repo is **private**. Cloudflare Pages on a private repo is normally a Pro-tier feature ($4/mo), but the workaround is that Cloudflare Pages has always allowed this on the free tier for read-only serving. Do NOT switch to a public repo — the encrypted data blob would be exposed and someone could brute-force the master key given enough time.

---

## If something breaks

### Case 1: I can't sign in

- Double-check username case (usernames aren't case-sensitive in the app, but browsers sometimes autocapitalize)
- Double-check password (no autocomplete — you're typing fresh)
- Hard-refresh the page: **Cmd+Shift+R** (Mac) or **Ctrl+Shift+R** (Windows)
- Try a different browser or a private window
- If still stuck, another admin needs to reset your password via the Admin tab

### Case 2: The dashboard loads but shows no data

Most likely the last CSV rebuild wrote a bad `index.html`. Check:

1. Is there an `index.html` in the repo at all?
2. Does it look like binary garbage or actual HTML? (Should be actual HTML with an encrypted-data script tag inside)
3. If broken, run `./update.sh` again after verifying the CSVs in `~/Documents/IT Access Data/` are complete and current

### Case 3: A user I just added in the Admin tab can't sign in

You forgot to move the downloaded `index.html` into the repo + push. Steps 3-5 in "How adding a user works" above.

### Case 4: The account-issued checkboxes disappeared

Localstorage was cleared (browser reset, clearing cookies, incognito mode). Restore from your last **Export tracking** JSON via the **Import tracking** button.

### Case 5: The dashboard is offline (`it-dashboard-bcf.pages.dev` won't load)

- Check `status.cloudflare.com` for Pages outages
- Try loading `https://pvme2013-png.github.io/it-dashboard/` as a fallback (may or may not be enabled)
- Contact Rothstein — worst case, download the encrypted `index.html` from GitHub and open it as a local file

### Case 6: Rolling back a bad commit

Every deploy is a git commit. To revert:

1. Sign in to GitHub as `pvme2013-png` — get the login from Rothstein or the succession folder
2. Go to `https://github.com/pvme2013-png/it-dashboard/commits/main`
3. Find the last good commit, click **Revert**, confirm
4. Cloudflare Pages auto-redeploys within ~30 seconds

---

## Adding a new admin

Two-step process:

### Step 1: Add them in the Admin tab

Sign in as an existing admin. Go to Admin tab. Add user → username, password, role = admin.

The browser downloads a new `index.html`.

### Step 2: Ship the new index.html

Move the downloaded file into `~/Documents/Projects/it-dashboard/`, overwriting the current `index.html`. Then:

```
cd ~/Documents/Projects/it-dashboard
git add index.html
git commit -m "Add admin: <username>"
git push
```

Cloudflare auto-deploys. New admin can sign in from the live URL with the password you set.

### Backup users.json

After adding any admin, **back up the updated `users.json`** to your password manager. This file gained a new entry and if you lose it, that entry is gone too.

---

## Removing an admin

Two ways:

- **Preferred:** In the Admin tab → Delete user → pick their username → confirm. Downloads a new `index.html`. Commit + push. Their credentials are dead as soon as the deploy lands.
- **Emergency:** Change your admin password immediately (Admin tab → Reset password), commit + push. They can't sign in anymore because their password-derived key still wraps the old master, but the master itself is what encrypts the data — and if you rotate all admin passwords, the old wrapper is stale. Rothstein: verify with a test account before relying on this in a real removal.

---

## Glossary

Non-technical definitions of terms in this manual.

| Term | Plain English |
|---|---|
| **M365** | Microsoft 365 — the church's Microsoft cloud tenant (Outlook, SharePoint, Teams, OneDrive) |
| **Tenant** | The church's own private slice of Microsoft's cloud — where all our data lives |
| **User** | One M365 account (a person with a login) |
| **Group** | A collection of users — security group, distribution list, or M365 group |
| **License** | The Microsoft plan attached to a user account (Business Basic, Business Standard, etc.) |
| **Provision** | To create the M365 account on Microsoft's side |
| **Issue** | To actually hand off the credentials to the person who's supposed to use it |
| **Role** | admin, manager, or viewer — controls what you can do in the dashboard |
| **AES-GCM** | The encryption algorithm protecting the data blob inside `index.html` |
| **PBKDF2** | The key derivation function that turns your password into a decryption key (600,000 rounds of SHA-256) |
| **Master key** | The shared AES key that actually encrypts/decrypts the data. Every user's password wraps a copy of it. |
| **users.json** | The local-only file with the master key + every user's wrapped key. **CRITICAL to back up.** Never commit. |
| **build.py** | Python script that rebuilds `index.html` from fresh CSVs while preserving existing accounts |
| **template.html** | The source HTML — edit this if you want to change the app itself |
| **update.sh** | Convenience script that runs `build.py` and opens the result in your browser |
| **manage_users.py** | Command-line tool for creating the very first admin. Do not use after bootstrap. |
| **localStorage** | Browser-local storage where account-issued checkboxes live. Per-device, not synced. |
| **Cloudflare Pages** | The static-site hosting service serving `it-dashboard-bcf.pages.dev` |
| **Auto-deploy** | Every push to `main` triggers a rebuild and re-serve within ~30 seconds |

---

## Where to get more help

**Fast questions / anything broken:** Rothstein Campbell — `Italcod2025@abundantlifecod.org` (church) or `rothstein@pvme.org` (personal)

**Full technical detail** (for developers, auditors, IT succession): see the repo README + git history

**Succession-planning docs:** `~/Documents/Succession/` — inventory, backup-email plan, "if I'm gone" letter, password-manager setup

**Public app roster** (list of everything ALCOD + PVME runs online): `https://apps-links.pages.dev`
