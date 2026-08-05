# IT Access Dashboard — User Manual

Plain-English guide for the IT Access Dashboard — the encrypted single-page web app Rothstein uses to view ALCOD's M365 users, groups, and account-issuance status.

Audience: Rothstein, any ministry leaders given dashboard access, and a future church IT admin taking this over.

---

## What is this app?

It's a **single static HTML file** (`index.html`) that holds AES-encrypted data. On sign-in, a shared 6-digit PIN decrypts the data blob in your browser. If someone downloads the file from Cloudflare Pages without the PIN, they see encrypted bytes and nothing else.

**Live URL:** `https://it-dashboard-bcf.pages.dev`

This app is for:

- **You (Rothstein)** — the primary user, checking M365 state from your phone during a meeting or on the go
- **Ministry leaders you've shared the PIN with** — everyone uses the same PIN
- **A future church IT admin** — someone taking over this system if you're not available

There is no ongoing hosting cost, no cloud database, no server. The dashboard is a single encrypted file on Cloudflare Pages (free tier), and every browser decrypts it locally in memory. No PII ever leaves the browser.

---

## Getting started

### 1. Open the dashboard

In any browser — mobile, tablet, or desktop:

```
https://it-dashboard-bcf.pages.dev
```

The first thing you see is a `🔒 IT Access Dashboard` sign-in screen with a single 6-digit PIN field.

### 2. Enter the PIN

Type the 6 digits. The dashboard auto-submits as soon as the 6th digit is entered.

- **Correct PIN** → the dashboard loads
- **Wrong PIN** → red "Incorrect PIN" error; input clears; try again

There's no username. There's no "remember me". Everyone on staff uses the same PIN.

### 3. What you'll see after sign-in

- **Header** — "IT Access Dashboard", Sign Out button
- **Data timestamp** — when the CSVs were last exported (so you know how fresh this is)
- **Two tabs** — Users, Groups

---

## Everyday tasks — Users tab

**Default tab.** Shows every M365 user in the ALCOD tenant.

### Searching for someone

Type any part of their name, email, department, or phone number in the search box. Case-insensitive. Results update as you type.

### Filtering by license

The "All licenses" dropdown lets you narrow to only users with a specific license (e.g., "Microsoft 365 Business Basic").

### Filtering by "account issued"

The "All accounts" dropdown filters to:
- **Account issued** — you've handed this person their credentials
- **Not issued** — you haven't yet

This is your personal admin worklist for onboarding.

### Marking an account issued

Click the checkbox in the leftmost "Issued" column for the user's row. The dashboard remembers this **on your device** (localStorage). It doesn't sync automatically across devices.

### Syncing tracking across devices

If you want the same issued-flags on your phone and laptop:

1. On the device where you've been marking checkboxes, click **Export tracking** — downloads a JSON file
2. Transfer that file to the other device (AirDrop, email, cloud folder)
3. On the other device, click **Import tracking** and pick the JSON file

---

## Everyday tasks — Groups tab

Shows every M365 group in the ALCOD tenant.

### Searching for a group

Type any part of the group name, email, or description in the search box.

### Filtering by privacy

The "All privacy" dropdown lets you narrow to Private or Public groups.

### What you can see per group

- Group name
- Primary email address
- Description
- Privacy (Private / Public)
- Teams-enabled (Yes / No)
- Created date

---

## Refreshing the M365 data

The dashboard's data is baked into `index.html` at build time. To pull in new users/groups from Microsoft 365:

### 1. Export CSVs from Microsoft 365

- **Users CSV:** Microsoft 365 admin center → Users → Active users → Export users
- **Groups CSV:** Microsoft 365 admin center → Teams & groups → Active teams and groups → Export

Save both to `~/Documents/IT Access Data/`. Keep the timestamped filenames — the build script picks the newest matching file automatically.

### 2. Run the rebuild

```bash
cd ~/Documents/Projects/it-dashboard
./update.sh
```

This runs `build.py`, which:
- Reads the newest `users_*.csv` and `Groups*.csv`
- Reads your PIN from the local `.pin` file (gitignored)
- Re-encrypts the data blob with a fresh salt + nonce
- Writes the new `index.html`

### 3. Commit + push

```bash
git add index.html
git commit -m "Refresh M365 data $(date +%Y-%m-%d)"
git push
```

Cloudflare Pages auto-deploys within ~30 seconds. Anyone with the URL now sees the fresh data.

---

## Changing the PIN

**When to change:** if the PIN leaks, if someone with dashboard access leaves the ministry, or as routine hygiene.

1. Edit `~/Documents/Projects/it-dashboard/.pin` with your new 6-digit PIN
2. Run `./update.sh` (or `python3 build.py`)
3. Commit + push `index.html`
4. Tell every user the new PIN through a secure channel

The old PIN stops working the moment the new `index.html` is live at Cloudflare.

---

## The `.pin` file

`~/Documents/Projects/it-dashboard/.pin` holds the current PIN (6 digits + newline).

- **Gitignored** — never committed to GitHub
- **Required for rebuilds** — `build.py` refuses to run without it
- **Not required for daily use** — dashboard users don't need this file; they just need the URL + PIN

If `.pin` gets deleted, recreate it with the current PIN — no data loss, since the encryption is derived from the PIN alone (no separate master key).

If you also forget the PIN and lose the `.pin` file:
1. Pick a new PIN, put it in `.pin`
2. Run `build.py`
3. All previously deployed `index.html` files become unreadable (nobody can log in with the old PIN)
4. Notify all users of the new PIN

---

## Publishing / auto-deploy

Every push to `main` on the GitHub repo (`pvme2013-png/it-dashboard`) triggers Cloudflare Pages to rebuild and serve the new version at `it-dashboard-bcf.pages.dev`. Total round-trip: git push → live in ~30 seconds.

---

## If something breaks

### Case 1: I can't sign in
- Confirm you're entering the current PIN (check with Rothstein if unsure)
- Reload the page (Cmd/Ctrl + Shift + R for a hard refresh — kills any stale cached HTML)
- If Rothstein just pushed a new build, the PIN may have changed

### Case 2: The Users tab is empty or stale
- The tab shows whatever was in the CSV at the last build. To refresh, see [Refreshing the M365 data](#refreshing-the-m365-data).

### Case 3: The tracking checkboxes reset themselves
- Tracking lives in localStorage, per-browser. Clearing site data / switching browsers / private windows loses it. Use Export/Import to sync.

### Case 4: The dashboard is offline (`it-dashboard-bcf.pages.dev` won't load)
- Check Cloudflare Pages status: https://www.cloudflarestatus.com
- Try `https://github.com/pvme2013-png/it-dashboard/blob/main/index.html` as a fallback — you won't get the styled UI but the encrypted data is right there

### Case 5: `build.py` errors
- **"`.pin` file not found"** — create it with `echo YOUR_PIN > .pin` (replace with the real 6-digit PIN)
- **"`.pin` must contain exactly 6 digits"** — check for stray whitespace or non-digit chars
- **"No files matching users_*.csv"** — export fresh CSVs to `~/Documents/IT Access Data/`

---

## Glossary

| Term | Meaning |
|---|---|
| **AES-GCM** | The authenticated-encryption algorithm protecting the data blob |
| **PBKDF2** | Turns your 6-digit PIN into a 32-byte encryption key via 600,000 hash iterations. Slows brute-force attacks. |
| **Salt / Nonce** | Random bytes stored alongside the ciphertext; regenerated on every rebuild |
| **Cloudflare Pages** | The static-site hosting service serving `it-dashboard-bcf.pages.dev` |
| **localStorage** | Per-browser key-value store; where the "account issued" checkmarks live |

---

## Related

**GitHub repo:** `https://github.com/pvme2013-png/it-dashboard` (public — safe because encryption is client-side)
**Public app roster** (list of everything ALCOD + PVME runs online): `https://apps-links.pages.dev`
