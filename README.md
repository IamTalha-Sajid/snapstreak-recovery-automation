# Snapchat Streak Restore Form Automation

Fills the [Snapchat streak restore request form](https://help.snapchat.com/hc/en-us/articles/7012318024852-I-lost-my-Streak-How-do-I-restore-it) once per friend username. Opens one browser tab per friend with the form filled; **the script does not submit** (the form has CAPTCHA). You solve the CAPTCHA and submit each tab manually.

## Requirements

- Python 3
- Playwright

## Setup

1. Create and use a virtual environment (recommended on Arch and other PEP 668 systems):

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # on Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Install the browser (Firefox by default). Run this with the venv activated:

   ```bash
   playwright install firefox
   ```

3. Set your Snapchat details (do not commit these):

   ```bash
   export SNAPCHAT_USERNAME="your_snapchat_username"
   export SNAPCHAT_EMAIL="your_email@example.com"
   export SNAPCHAT_MOBILE="+1234567890"
   ```

   See `config.example` for a template.

4. Create a usernames file (one friend’s Snapchat username per line). You can copy and edit the example:

   ```bash
   cp usernames.example.txt usernames.txt
   # Edit usernames.txt and add your friends' usernames.
   ```

## Usage

With the venv activated (e.g. `source .venv/bin/activate`), run:

**Default (launch Firefox, one tab per friend, fill only, no submit):**

```bash
python fill_streak_form.py --usernames usernames.txt
```

**Use an already-open Chrome instead of launching Firefox:**

1. Start Chrome with remote debugging:

   ```bash
   google-chrome --remote-debugging-port=9222
   ```

2. Run the script with the CDP URL:

   ```bash
   python fill_streak_form.py --usernames usernames.txt --cdp-url http://localhost:9222
   ```

**Dry run (navigate and log, do not fill):**

```bash
python fill_streak_form.py --usernames usernames.txt --dry-run
```

## After the script runs

You will have one tab per username, each with the form filled. Solve the CAPTCHA and click Submit in each tab yourself.

## Form field selectors

The script finds fields by label text (e.g. "Username", "Email associated with your Snapchat account", "Mobile Number", "Your friend's Snapchat username"). If the Snapchat help form changes and filling fails, run with `--dry-run` and inspect the page, or adjust the labels in `fill_streak_form.py` to match the live form.
