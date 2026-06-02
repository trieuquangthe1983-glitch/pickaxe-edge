# Automation — Windows Task Scheduler setup

Two scheduled jobs run the self-mining loop hands-off:

| Job | Script | Cadence | What it does |
| --- | --- | --- | --- |
| Daily dig | `scripts/daily_dig.py` | Every morning | Generates today's post brief(s), logs them, publishes via the configured backend |
| Weekly review | `scripts/weekly_review.py` | Once a week | Runs the learner and emails you what worked + what to do next |

Both write to the SAME SQLite DB (`~/.pickaxe-edge/snapshots.db` by default),
so the weekly review sees what the daily job logged.

---

## Prerequisites (one-time)

1. Know your Python path:
   ```powershell
   (Get-Command python).Source
   # e.g. C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe
   ```
2. Know your project path: `C:\Users\Administrator\pickaxe-edge`
3. Decide the publish mode for the daily job:
   - `markdown_queue` (recommended to start): appends drafts to a text file you
     review each morning, then post manually. Zero risk, full control.
   - `webhook`: real auto-post via a Make/Zapier/n8n/Buffer webhook (see
     "Real auto-posting" below).
   - `dry_run`: just prints; nothing is queued.

---

## Job 1: Daily dig (08:00 every day)

### Option A — the GUI (Task Scheduler app)

1. Press `Win`, type **Task Scheduler**, open it.
2. Right pane -> **Create Task** (NOT "Create Basic Task" — we need arguments).
3. **General** tab:
   - Name: `Pickaxe Daily Dig`
   - Select **Run whether user is logged on or not**.
   - Check **Run with highest privileges**.
4. **Triggers** tab -> **New**:
   - Begin the task: **On a schedule**
   - **Daily**, recur every **1** day, start time **08:00:00**.
   - OK.
5. **Actions** tab -> **New**:
   - Action: **Start a program**
   - Program/script:
     ```
     C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe
     ```
   - Add arguments:
     ```
     C:\Users\Administrator\pickaxe-edge\scripts\daily_dig.py crypto_trading --publish markdown_queue --queue C:\Users\Administrator\pickaxe-edge\publish_queue.txt
     ```
   - Start in (IMPORTANT — sets the working dir so imports resolve):
     ```
     C:\Users\Administrator\pickaxe-edge
     ```
   - OK.
6. **Conditions** tab: uncheck **Start the task only if the computer is on AC
   power** (so it runs on a laptop on battery).
7. **Settings** tab: check **Run task as soon as possible after a scheduled
   start is missed** (catches up if the PC was off at 08:00).
8. OK. Enter your Windows password if prompted.

### Option B — one PowerShell command (faster)

Run PowerShell **as Administrator**:

```powershell
# NOTE: do NOT name the variable $args — that's a reserved PowerShell automatic
# variable (an array), and -Argument will reject it. Use $taskArgs.
$py   = (Get-Command python).Source
$proj = "C:\Users\Administrator\pickaxe-edge"
$taskArgs = "$proj\scripts\daily_dig.py crypto_trading --publish markdown_queue --queue $proj\publish_queue.txt"

$action   = New-ScheduledTaskAction -Execute $py -Argument $taskArgs -WorkingDirectory $proj
$trigger  = New-ScheduledTaskTrigger -Daily -At 8:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd
Register-ScheduledTask -TaskName "Pickaxe Daily Dig" -Action $action -Trigger $trigger -Settings $settings -Description "Generate + log today's self-mining brief"
```

> If `$py` comes back empty (you use the `py` launcher, not `python`), hardcode
> the full path instead, e.g.
> `$py = "C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe"`.

### Test it immediately (don't wait until 08:00)

```powershell
Start-ScheduledTask -TaskName "Pickaxe Daily Dig"
Start-Sleep -Seconds 5
Get-Content C:\Users\Administrator\pickaxe-edge\publish_queue.txt -Tail 30
```

You should see today's brief appended to the queue file.

---

## Job 2: Weekly review email (Monday 07:30)

This emails you the learner's findings via Resend (same setup as the Gumroad
webhook). It needs three env vars visible to the scheduled task. The cleanest
way on Windows is a tiny wrapper `.cmd` that sets them, so secrets aren't baked
into the Task Scheduler arguments.

### Step 1 — create the wrapper script

Create `C:\Users\Administrator\pickaxe-edge\run_weekly_review.cmd` with this
content (fill in your real values):

```bat
@echo off
set RESEND_API_KEY=re_xxxxxxxxxxxxxxxxxxxxx
set RESEND_FROM_EMAIL=packs@yourdomain.com
set REVIEW_TO_EMAIL=you@youremail.com
set EMAIL_PROVIDER=resend
set APP_URL=https://your-app.streamlit.app
cd /d C:\Users\Administrator\pickaxe-edge
python scripts\weekly_review.py crypto_trading
```

> This .cmd contains secrets — it lives only on your machine and is gitignored
> (the repo ignores `*.cmd`? verify; if not, never commit it). Keep it local.

### Step 2 — schedule the wrapper

PowerShell as Administrator:

```powershell
$proj = "C:\Users\Administrator\pickaxe-edge"
$action  = New-ScheduledTaskAction -Execute "$proj\run_weekly_review.cmd" -WorkingDirectory $proj
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 7:30am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName "Pickaxe Weekly Review" -Action $action -Trigger $trigger -Settings $settings -Description "Email the weekly self-mining learner digest"
```

### Test it (without emailing)

```powershell
cd C:\Users\Administrator\pickaxe-edge
python scripts\weekly_review.py crypto_trading --dry-run
```

This prints the digest to the console. When it looks right, trigger the real
task:

```powershell
Start-ScheduledTask -TaskName "Pickaxe Weekly Review"
```

Check your inbox (and spam) within a minute.

---

## Real auto-posting (the `webhook` publish mode)

To make the daily job actually POST to your platforms (not just queue a file):

1. Create a free automation at **Make.com** (or Zapier / n8n / Buffer).
2. Add a **Webhook trigger** -> it gives you a unique URL.
3. After the webhook, add modules that post to each platform you've connected
   there (X, LinkedIn, etc.). Map the incoming JSON fields:
   `hook`, `body_outline`, `cta`, `target_platform`, `topic`.
4. Point the daily job at that webhook:
   ```
   ... scripts/daily_dig.py crypto_trading --publish webhook
   ```
   and set the env var (in a wrapper .cmd like above):
   ```bat
   set PICKAXE_PUBLISH_WEBHOOK=https://hook.make.com/your-unique-id
   ```

The draft JSON is posted to your hub, which fans out to every connected
platform. PICKAXE-EDGE never touches platform OAuth — the hub owns that.

> Honesty note: full auto-posting means content goes live without you reading
> it. Start with `markdown_queue` for the first 2 weeks until you trust the
> drafts, THEN switch to `webhook`.

---

## Managing the tasks

```powershell
# See them
Get-ScheduledTask -TaskName "Pickaxe*"
# Run now
Start-ScheduledTask -TaskName "Pickaxe Daily Dig"
# See last run result (0x0 = success)
Get-ScheduledTaskInfo -TaskName "Pickaxe Daily Dig"
# Disable / re-enable
Disable-ScheduledTask -TaskName "Pickaxe Daily Dig"
Enable-ScheduledTask  -TaskName "Pickaxe Daily Dig"
# Remove
Unregister-ScheduledTask -TaskName "Pickaxe Daily Dig" -Confirm:$false
```

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Task runs, result `0x1` | Wrong path. Verify Python path + `Start in` directory. |
| `ModuleNotFoundError: core` | `Start in` / `WorkingDirectory` not set to the project root. |
| Daily job runs but queue file empty | It was a rest/plan day (Sat) — no post scheduled. Normal. |
| Weekly email never arrives | Resend env vars missing in the wrapper .cmd, or domain not verified. Run `--dry-run` to confirm the digest builds, then check Resend dashboard -> Emails. |
| DB has no data for weekly review | The daily job uses a different `PICKAXE_DB_PATH` than the weekly one. Set the same value in both wrappers, or leave both unset to share the default. |
