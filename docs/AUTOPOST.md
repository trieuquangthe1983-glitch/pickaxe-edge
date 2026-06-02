# Auto-posting & email — Resend vs Reddit vs the rest

First, clear up a common confusion:

| Tool | What it does | What it CANNOT do |
| --- | --- | --- |
| **Resend** | Sends **email** (buyer token emails + your weekly review) | Does NOT post to Reddit/X/any social platform |
| **Reddit API** | Posts a **real submission** to a subreddit | Only Reddit |
| **Webhook hub** (Make/Zapier/Buffer) | Fans out a post to X/LinkedIn/etc. | Needs you to wire each platform there |

So: Resend = email channel. Reddit = the one platform we auto-post to directly,
because it has a free, usable API. The others go through a webhook hub.

---

## Part 1 — Resend (email): buyer tokens + weekly review

You already have a Resend API key. This wires it so (a) buyers get their pack
token by email after purchase, and (b) you get the weekly self-mining digest.

### What you need
- A Resend account + verified sending domain (e.g. `yourdomain.com`).
- `RESEND_API_KEY` (starts `re_...`).
- `RESEND_FROM_EMAIL` — any address on the verified domain, e.g.
  `packs@yourdomain.com`.

### Where to set it

**On Render (the webhook service — for buyer token emails):**
Render dashboard -> your service -> Environment:
```
EMAIL_PROVIDER     = resend
RESEND_API_KEY     = re_xxxxxxxxxxxx
RESEND_FROM_EMAIL  = packs@yourdomain.com
```

**Locally (for the weekly review email):** in your `run_weekly_review.cmd`
wrapper (see AUTOMATION.md):
```bat
set EMAIL_PROVIDER=resend
set RESEND_API_KEY=re_xxxxxxxxxxxx
set RESEND_FROM_EMAIL=packs@yourdomain.com
set REVIEW_TO_EMAIL=you@youremail.com
```

### Test it (no real purchase needed)
```powershell
# Weekly review to your own inbox:
$env:EMAIL_PROVIDER="resend"; $env:RESEND_API_KEY="re_xxx"
$env:RESEND_FROM_EMAIL="packs@yourdomain.com"; $env:REVIEW_TO_EMAIL="you@you.com"
python scripts\weekly_review.py crypto_trading
# Check inbox (and spam). If it arrives, Resend is wired correctly.
```

If it lands in spam the first few times, that's normal for a new domain — it
improves as you send. Resend dashboard -> Emails shows delivery status.

---

## Part 2 — Reddit: real auto-posting

This actually submits posts to a subreddit from your account. Build a Reddit
"script" app (5 min), set 6 env vars, and the daily job posts your Reddit-
targeted briefs automatically.

### Step 1 — Create a Reddit script app (5 min)

1. Log in to the Reddit account you'll post from.
2. Go to https://www.reddit.com/prefs/apps
3. Scroll down -> **"create another app..."**
4. Fill in (type the REAL values, not these labels):
   - **name**: `pickaxe-edge`
   - type: **click the `script` radio button** so it's selected (not web/installed)
   - **description**: any real text, e.g. `personal posting tool`
   - **about url**: **LEAVE COMPLETELY EMPTY** (do not type words here — a
     non-URL value silently blocks the create button)
   - **redirect uri**: `http://localhost:8080` (required even though unused)
5. Click **create app**.
6. You now see, in the app box:
   ```
   pickaxe-edge
   personal use script
   abc123XYZ_def           <- THIS is client_id (~14-22 chars, right under
                              "personal use script", NO label — easy to miss)
   secret   aBcD1234...    <- this is client_secret
   ```

#### "create app" button does nothing / won't create — checklist
- **about url has text in it** -> clear it completely. Most common cause.
- **script radio not selected** -> click the circle so it fills in.
- **email not verified** on the Reddit account -> Settings -> Account ->
  verify email, then retry. Reddit blocks app creation for unverified accounts.
- **wrong page** -> use the classic URL `https://www.reddit.com/prefs/apps`
  (the new Developer Platform portal is different). Scroll to the bottom.
- **new / low-karma account** -> Reddit may block it. Don't let this stall you:
  run PLANT FLAG with `--publish markdown_queue` and post manually. Add the
  Reddit API later once the account has standing.

### Step 2 — Pick your target subreddit

For self-mining crypto, sensible subreddits: `CryptoCurrency`, `CryptoMarkets`,
`Bitcoin`. **Read each subreddit's rules first** — many ban self-promotion or
require a minimum account age/karma. Start where your account already has
standing.

> Reddit etiquette = survival. A brand-new account spamming links gets banned
> in hours. Post genuinely useful content, reply to comments, and don't drop
> external links in early posts.

### Step 3 — Set the env vars

Create a wrapper `run_daily_dig_reddit.cmd` (gitignored, like the others):
```bat
@echo off
set PICKAXE_PUBLISHER=reddit
set REDDIT_CLIENT_ID=your_client_id
set REDDIT_CLIENT_SECRET=your_secret
set REDDIT_USERNAME=your_reddit_username
set REDDIT_PASSWORD=your_reddit_password
set REDDIT_SUBREDDIT=CryptoCurrency
set REDDIT_USER_AGENT=pickaxe-edge/0.1 by u/your_reddit_username
cd /d C:\Users\Administrator\pickaxe-edge
python scripts\daily_dig.py crypto_trading
```

> **2FA note:** if your Reddit account has two-factor auth on, the password
> grant needs `password:2facode` which expires — impractical for automation.
> Use a dedicated posting account WITHOUT 2FA, or an app password if your
> account type supports it. A separate posting account is the clean answer.

> The User-Agent MUST be descriptive and include your username, per Reddit's
> API rules, or you'll get throttled/blocked.

### Step 4 — Test before automating

Dry-run first (prints, doesn't post):
```powershell
cd C:\Users\Administrator\pickaxe-edge
python scripts\daily_dig.py crypto_trading --publish dry_run
```

Then a real single post via the wrapper:
```powershell
.\run_daily_dig_reddit.cmd
```
Check the subreddit for your post. The script prints the posted URL on success,
or a clear reason on failure (e.g. `RATELIMIT`, `SUBREDDIT_NOREPLY`).

### Step 5 — Schedule it

In your Task Scheduler "Pickaxe Daily Dig" action (see AUTOMATION.md), point
the program at the wrapper instead of python directly:
- Program: `C:\Users\Administrator\pickaxe-edge\run_daily_dig_reddit.cmd`

Now each morning the job posts that day's Reddit-targeted brief automatically.

### Important: only Reddit-targeted briefs are posted

`RedditPublisher` posts ONLY drafts whose target platform is Reddit. On days
the calendar targets other platforms (Twitter, LinkedIn, ...), it returns
"skipped" for those — they're not lost, just not auto-posted by this rail.
To post those, use the webhook hub (Part 3).

---

## Part 3 — Everything else (X, LinkedIn, TikTok, YouTube, Substack)

These have paid/hostile/no public posting APIs, so the maintainable path is one
outbound webhook to an automation hub that you've connected to each platform.

1. Create a free scenario at **Make.com** (or Zapier / n8n / Buffer).
2. Add a **Webhook** trigger -> copy its unique URL.
3. After it, add a module per platform (Make has X, LinkedIn, etc.) and map the
   incoming JSON fields: `target_platform`, `topic`, `hook`, `body_outline`,
   `cta`.
4. Optionally branch on `target_platform` so each post goes to the right place.
5. Point the daily job at the hub:
   ```bat
   set PICKAXE_PUBLISHER=webhook
   set PICKAXE_PUBLISH_WEBHOOK=https://hook.make.com/your-unique-id
   ```

The draft JSON is POSTed to your hub, which fans out. PICKAXE-EDGE never holds
those platforms' OAuth tokens.

---

## Which rail when

| Goal | PICKAXE_PUBLISHER | Notes |
| --- | --- | --- |
| First 2 weeks — review before posting | `markdown_queue` | Drafts to a file you copy-paste. Safest. |
| Auto-post to Reddit | `reddit` | Direct API; this doc, Part 2. |
| Auto-post to X/LinkedIn/etc. | `webhook` | Via Make/Zapier hub, Part 3. |
| Just preview | `dry_run` | Prints, posts nothing (default). |

Recommended progression: `markdown_queue` (build trust in the drafts) ->
`reddit` (the one solid free API) -> add `webhook` for the rest once the
content is working.
