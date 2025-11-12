#!/usr/bin/env python3
"""
connect.py — Parallel Flipkart OTP runner (synchronized IMAP + mail.txt + coupon.txt support)
"""

import os
import time
import traceback
import multiprocessing
from multiprocessing import Process, Manager, Lock
from pathlib import Path

# === CONFIG ===
MAX_PARALLEL = 6
PROFILE_ROOT = "profiles"
SCREENSHOT_DIR = "screenshots"
MAIL_FILE = "mail.txt"
USED_MAIL_FILE = "used_mail.txt"
COUPON_FILE = "coupon.txt"
USED_COUPON_FILE = "used_coupon.txt"


# Flipkart account dataset template (we will build ACCOUNTS dynamically from mail.txt)
DEFAULT_NAME = "Rahul Kumar"
DEFAULT_PHONE = "9303530519"
DEFAULT_PINCODE = "842001"
DEFAULT_ADDR1 = "Near Durga Mandir"
DEFAULT_ADDR2 = "Ward 12"
DEFAULT_PRODUCTS = {
    "https://www.flipkart.com/fortune-premium-kachi-ghani-pure-mustard-oil-pet-bottle/p/itm0af4b553d6f2c?pid=EDOET83CVGZJEVB5&lid=LSTEDOET83CVGZJEVB5XUONVV&marketplace=GROCERY": 4
}

# Shared IMAP lock across processes
imap_lock = Lock()


def ensure_dirs():
    Path(PROFILE_ROOT).mkdir(parents=True, exist_ok=True)
    Path(SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)


def load_lines_unique(path):
    """Read file lines as stripped unique list (preserve order)"""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    # preserve order, remove duplicates
    return list(dict.fromkeys(lines))


def save_used_lines(used_list, src_file, used_file):
    """Append used_list to used_file, remove those lines from src_file."""
    if not used_list:
        return
    # append to used_file
    with open(used_file, "a", encoding="utf-8") as f:
        for item in used_list:
            f.write(item + "\n")
    # remove from source
    remaining = []
    if os.path.exists(src_file):
        with open(src_file, "r", encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]
        remaining = [l for l in lines if l not in used_list]
    with open(src_file, "w", encoding="utf-8") as f:
        for l in remaining:
            f.write(l + "\n")


def worker_run(account, results_list):
    """Each process runs its own browser and OTP fetch."""
    # account tuple format:
    # (email, name, phone, pincode, addr1, addr2, products_dict, coupon)
    email_addr = account[0]
    profile = Path(PROFILE_ROOT) / email_addr.split("@")[0]
    try:
        import imap as imap_module
        from main import FlipkartSniper

        print(f"[WORKER {email_addr}] starting, profile: {profile}")
        profile.mkdir(parents=True, exist_ok=True)

        # instantiate sniper — pass coupon param
        sniper = FlipkartSniper(
            phone_number=email_addr,
            address_data={
                "name": account[1],
                "phone": account[2],
                "pincode": account[3],
                "address_line1": account[4],
                "address_line2": account[5],
            },
            products_dict=account[6],
            coupon=account[7] if len(account) > 7 else None,
        )

        import inspect
        sig = None
        try:
            sig = inspect.signature(sniper.run)
        except Exception:
            pass

        # Sequential IMAP OTP handling
        print(f"[WORKER {email_addr}] waiting for IMAP lock...")
        with imap_lock:
            print(f"[WORKER {email_addr}] got IMAP lock → fetching OTP")
            time.sleep(2)  # slight stagger
            if sig and "otp_supplier" in sig.parameters:
                res = sniper.run(otp_supplier=imap_module.otp)
            else:
                imap_module.otp = imap_module.otp
                res = sniper.run()
            print(f"[WORKER {email_addr}] released IMAP lock")

        # collect whether coupon applied (FlipkartSniper sets self.coupon_applied)
        coupon_used = getattr(sniper, "coupon_applied", False)
        assigned_coupon = getattr(sniper, "coupon", None)

        results_list.append({
            "email": email_addr,
            "status": "SUCCESS",
            "result": str(res),
            "coupon": assigned_coupon,
            "coupon_used": bool(coupon_used)
        })
        print(f"[WORKER {email_addr}] done (coupon_used={coupon_used})")

        try:
            sniper.driver.quit()
        except Exception:
            pass

    except Exception as exc:
        tb = traceback.format_exc()
        print(f"[WORKER {email_addr}] CRASH: {exc}\n{tb}")
        results_list.append({"email": email_addr, "status": "FAILED", "error": str(exc), "trace": tb, "coupon": None, "coupon_used": False})
        try:
            if "sniper" in locals() and getattr(sniper, "driver", None):
                sniper.driver.quit()
        except Exception:
            pass


def main():
    ensure_dirs()

    # load mails & coupons
    emails = load_lines_unique(MAIL_FILE)
    coupons = load_lines_unique(COUPON_FILE)

    if not emails:
        print(f"[ERROR] No emails in {MAIL_FILE}. Exiting.")
        return

    # build accounts list; assign coupons sequentially (None if exhausted)
    ACCOUNTS = []
    for idx, email in enumerate(emails):
        coupon = coupons[idx] if idx < len(coupons) else None
        ACCOUNTS.append((
            email,
            DEFAULT_NAME,
            DEFAULT_PHONE,
            DEFAULT_PINCODE,
            DEFAULT_ADDR1,
            DEFAULT_ADDR2,
            DEFAULT_PRODUCTS,
            coupon,
        ))

    try:
        multiprocessing.set_start_method("spawn")
    except RuntimeError:
        pass  # already set once, safe to ignore
    manager = Manager()
    results = manager.list()

    procs = []
    active = []

    print(f"Starting parallel run for {len(ACCOUNTS)} accounts (max parallel = {MAX_PARALLEL})")
    start_time = time.time()

    for acct in ACCOUNTS:
        while sum(1 for p in active if p.is_alive()) >= MAX_PARALLEL:
            active = [p for p in active if p.is_alive()]
            time.sleep(0.5)

        p = Process(target=worker_run, args=(acct, results), daemon=False)
        p.start()
        active.append(p)
        procs.append(p)
        time.sleep(0.3)

    for p in procs:
        p.join()

    elapsed = time.time() - start_time
    print("\n=== SUMMARY ===")
    used_emails = []
    used_coupons = []
    for r in list(results):
        print(r)
        if r.get("status") == "SUCCESS":
            used_emails.append(r["email"])
            if r.get("coupon") and r.get("coupon_used"):
                used_coupons.append(r["coupon"])

    # move used mails and coupons
    save_used_lines(used_emails, MAIL_FILE, USED_MAIL_FILE)
    save_used_lines(used_coupons, COUPON_FILE, USED_COUPON_FILE)

    print(f"Elapsed: {elapsed:.1f}s")

    out_file = Path("parallel_results.txt")
    with out_file.open("w", encoding="utf-8") as f:
        f.write(f"Run at: {time.ctime()}\n")
        for r in list(results):
            f.write(str(r) + "\n")
    print(f"Results saved to: {out_file}")
    print(f"Used emails moved to {USED_MAIL_FILE}")
    print(f"Used coupons moved to {USED_COUPON_FILE}")


if __name__ == "__main__":
    main()
