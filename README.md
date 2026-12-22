# DAB-Lejerbo apartment alerts

1. Create a **public** GitHub repository and upload `watch.py`, `requirements.txt`, and `.github/workflows/watch.yml` preserving paths. Keep `listings.json` committed after first run. Do not upload passwords.
2. In Google Account → Security, enable 2-Step Verification and create an **App password** (if available for your account). This is not your normal Gmail password.
3. GitHub repository → Settings → Secrets and variables → Actions → New repository secret. Add:
   - `GMAIL_USER`: your Gmail address
   - `GMAIL_APP_PASSWORD`: your 16-character Google app password
   - `ALERT_EMAIL`: the email address to receive alerts (can be same Gmail)
4. Repository → Actions → Apartment watch → Run workflow. Check logs. First run establishes baseline and sends no email.
5. Subsequent runs are scheduled every 5 minutes, but GitHub may delay/drop scheduled runs. Ensure Actions are enabled and the workflow is on the default branch.
6. On iPhone, enable notifications for the Gmail app and the receiving account.

## Limitations
- This is a starting parser based on the page's visible text. Test it against the live website; address extraction may need tailoring if page markup changes or addresses appear in different formats.
- The regex may include false positives or miss some apartments. Inspect the first committed `listings.json` to confirm each key is an actual unit. The monitor is not guaranteed to identify only genuinely new listings until validated.
- When a listing disappears and later returns, it may be reported as new. For stricter detection, retain an all-time set of seen identifiers rather than only current listings.
- Gmail has sending limits, and GitHub schedules are best-effort. A public repo exposes the code and listing history, but not GitHub Actions secrets.
- Never commit the app password. If an alert email fails, state will not advance.
