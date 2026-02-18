#!/usr/bin/env python3
"""
Snapchat Streak Restore form filler.
Opens one tab per friend username, fills the form (no submit; CAPTCHA is manual).
"""

import argparse
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ARTICLE_URL = "https://help.snapchat.com/hc/en-us/articles/7012318024852-I-lost-my-Streak-How-do-I-restore-it"
NAV_TIMEOUT_MS = 30_000
FORM_READY_TIMEOUT_MS = 15_000


def load_usernames(path: Path) -> list[str]:
    """Load friend usernames from file: one per line, strip whitespace, skip empty and # lines."""
    if not path.exists():
        raise FileNotFoundError(f"Usernames file not found: {path}")
    lines = path.read_text().strip().splitlines()
    usernames = []
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#"):
            usernames.append(s)
    return usernames


def get_config() -> tuple[str, str, str]:
    """Read SNAPCHAT_USERNAME, SNAPCHAT_EMAIL, SNAPCHAT_MOBILE from env."""
    username = os.environ.get("SNAPCHAT_USERNAME", "").strip()
    email = os.environ.get("SNAPCHAT_EMAIL", "").strip()
    mobile = os.environ.get("SNAPCHAT_MOBILE", "").strip()
    if not username or not email or not mobile:
        print(
            "Error: Set SNAPCHAT_USERNAME, SNAPCHAT_EMAIL, and SNAPCHAT_MOBILE in the environment.",
            file=sys.stderr,
        )
        sys.exit(1)
    return username, email, mobile


def _input_for_label(form, page, label_pattern: str, exact: bool = True):
    """Resolve input from form by label text (avoids relying on numeric field IDs)."""
    if exact:
        label = form.locator("label").filter(has_text=re.compile(re.escape(label_pattern) + r"$")).first
    else:
        label = form.locator("label").filter(has_text=label_pattern).first
    for_id = label.get_attribute("for")
    if for_id:
        return page.locator(f"#{re.escape(for_id)}")
    # Fallback: input in same form-field as this label
    return label.locator("xpath=ancestor::div[contains(@class, 'form-field')]//input[@type='text']").first


def fill_form(page, username: str, email: str, mobile: str, friend_username: str, dry_run: bool) -> None:
    """Go to article, click form link, wait for form, then fill fields by label text. Does not submit."""
    page.goto(ARTICLE_URL, timeout=NAV_TIMEOUT_MS)
    page.wait_for_load_state("domcontentloaded", timeout=NAV_TIMEOUT_MS)
    page.wait_for_load_state("networkidle", timeout=NAV_TIMEOUT_MS)

    # Click link to the request form (by text "this form" or by href; avoids breakage if link text changes)
    form_link = (
        page.get_by_role("link", name=re.compile(r"this\s+form", re.I))
        .or_(page.locator("main a[href*='/requests/new']"))
        .or_(page.locator("a[href*='/requests/new']"))
        .first
    )
    form_link.wait_for(state="visible", timeout=FORM_READY_TIMEOUT_MS)
    form_link.click()

    page.wait_for_load_state("domcontentloaded", timeout=NAV_TIMEOUT_MS)
    page.wait_for_load_state("networkidle", timeout=NAV_TIMEOUT_MS)

    form = page.locator("form#new_request").or_(page.locator("form.request-form")).first
    form.wait_for(state="visible", timeout=FORM_READY_TIMEOUT_MS)

    # Wait for first visible field by label (no hardcoded IDs)
    _input_for_label(form, page, "Username", exact=True).wait_for(state="visible", timeout=FORM_READY_TIMEOUT_MS)

    if dry_run:
        print(f"  [dry-run] Would fill form for friend: {friend_username}")
        return

    def fill_by_label(label_text: str, value: str, exact: bool = True) -> None:
        loc = _input_for_label(form, page, label_text, exact=exact)
        loc.scroll_into_view_if_needed(timeout=FORM_READY_TIMEOUT_MS)
        loc.fill(value)

    fill_by_label("Username", username)
    fill_by_label("Email", email)  # exact to avoid "Your email address" (hidden field)
    fill_by_label("Mobile Number", mobile)
    fill_by_label("Friend's Username", friend_username, exact=False)  # may have "(limit 1 per submission)"


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill Snapchat streak restore form (one tab per friend; no submit).")
    parser.add_argument("--usernames", type=Path, default=Path("usernames.txt"), help="Path to file with friend usernames (one per line)")
    parser.add_argument("--cdp-url", type=str, default=None, help="If set, connect to existing Chrome via CDP (e.g. http://localhost:9222) instead of launching Firefox")
    parser.add_argument("--dry-run", action="store_true", help="Navigate and log only; do not fill fields")
    args = parser.parse_args()

    usernames = load_usernames(args.usernames)
    if not usernames:
        print("No usernames to process. Add lines to the usernames file.", file=sys.stderr)
        sys.exit(1)

    my_username, my_email, my_mobile = get_config()

    with sync_playwright() as p:
        if args.cdp_url:
            browser = p.chromium.connect_over_cdp(args.cdp_url)
        else:
            browser = p.firefox.launch(headless=False)

        context = browser.contexts[0] if browser.contexts else browser.new_context()
        # One page to start (first tab); further tabs opened via window.open in same window
        current_page = context.pages[0] if context.pages else context.new_page()

        for i, friend in enumerate(usernames):
            if i > 0:
                # Open a new tab in the same window via JS (new_page() can open a new window in Firefox)
                with context.expect_page(timeout=NAV_TIMEOUT_MS) as ev:
                    current_page.evaluate("window.open('about:blank')")
                current_page = ev.value
            page = current_page
            try:
                print(f"Filling form for friend: {friend}")
                fill_form(page, my_username, my_email, my_mobile, friend, args.dry_run)
            except Exception as e:
                print(f"  Error for {friend}: {e}", file=sys.stderr)

        print(f"Done. {len(usernames)} tab(s) ready. Solve CAPTCHA and submit each tab manually.")
        input("Press Enter when finished to close this window...")


if __name__ == "__main__":
    main()
