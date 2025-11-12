#!/usr/bin/env python3
"""
imap.py — Safe Flipkart OTP Extractor (Zoho Mail, single-use)
Prevents duplicate OTP reads across parallel workers.
"""

import imaplib
import email
import re
from email.header import decode_header
from datetime import datetime, timedelta, timezone

# ---------- CONFIG ----------
IMAP_HOST = "imappro.zoho.in"
IMAP_PORT = 993
LOGIN_EMAIL = "work@clyro.sbs"
PASSWORD = "7Kak6MZyimzB"
MAILBOX = "Notification"

SUBJECT_TOKEN = "Flipkart Account -"
EXPECTED_SENDER = "noreply@rmo.flipkart.com"
OTP_RE = re.compile(r"\b(\d{4,8})\b")
SEARCH_SINCE_MINUTES = 20


def decode_hdr(hdr):
    """Decode MIME header safely."""
    if not hdr:
        return ""
    parts = decode_header(hdr)
    return "".join(
        p.decode(enc or "utf-8", errors="ignore") if isinstance(p, bytes) else p
        for p, enc in parts
    )


def otp(target_email):
    """
    Fetch latest Flipkart OTP for the given Delivered-To email.
    Ensures each OTP mail is used once (marked seen + deleted).
    """
    since_dt = datetime.now(timezone.utc) - timedelta(minutes=SEARCH_SINCE_MINUTES)
    since_str = since_dt.strftime("%d-%b-%Y")

    print(f"[IMAP] Connecting to Zoho for {target_email}...")
    mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
    mail.login(LOGIN_EMAIL, PASSWORD)
    mail.select(f'"{MAILBOX}"')

    # Only search unseen messages since time
    search_criteria = f'(UNSEEN SINCE "{since_str}")'
    typ, data = mail.search(None, search_criteria)
    if typ != "OK" or not data or not data[0]:
        print(f"[IMAP] No unseen mails, fallback to all recent for {target_email}...")
        typ, data = mail.search(None, f'(SINCE "{since_str}")')

    mail_ids = data[0].split()
    if not mail_ids:
        print("[IMAP] No OTP emails found.")
        mail.logout()
        return None

    for msg_id in reversed(mail_ids[-10:]):
        typ, msg_data = mail.fetch(msg_id, "(RFC822)")
        if typ != "OK" or not msg_data:
            continue

        msg = email.message_from_bytes(msg_data[0][1])
        subj = decode_hdr(msg.get("Subject", ""))
        from_email = msg.get("From", "").lower()
        to_email = (
            msg.get("Delivered-To")
            or msg.get("To")
            or msg.get("X-Envelope-To")
            or ""
        ).lower()

        # Filter strictly by sender + receiver
        if SUBJECT_TOKEN.lower() not in subj.lower():
            continue
        if EXPECTED_SENDER not in from_email:
            continue
        if target_email.lower() not in to_email:
            continue

        otp_match = OTP_RE.search(subj)
        if not otp_match:
            # Fallback: extract from body
            body = None
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        try:
                            body = part.get_payload(decode=True).decode(errors="ignore")
                            break
                        except Exception:
                            pass
            else:
                try:
                    body = msg.get_payload(decode=True).decode(errors="ignore")
                except Exception:
                    pass
            if body:
                otp_match = OTP_RE.search(body)

        if otp_match:
            otp_val = otp_match.group(1)

            # ✅ Mark as seen immediately
            mail.store(msg_id, "+FLAGS", "\\Seen")

            # ✅ Then mark for deletion
            mail.store(msg_id, "+FLAGS", "\\Deleted")
            mail.expunge()

            print(f"[IMAP] Found OTP for {target_email}: {otp_val}")
            mail.logout()
            return otp_val

    mail.logout()
    print(f"[IMAP] OTP not found for {target_email}.")
    return None
