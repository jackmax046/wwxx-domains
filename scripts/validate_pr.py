#!/usr/bin/env python3
"""Validate a 2-char domain claim PR. Data-only: never executes PR content.

Usage: validate_pr.py --root <pr-checkout> --author-id <github numeric id>
       --author-login <login> --changed-file <path> [--changed-file ...]
       [--account-age-days N] [--existing-claims claims.json]
Exit 0 = pass (auto-eligible), 2 = manual review, 1 = reject.
"""
import argparse, json, os, re, sys

SUFFIXES = {"wwxx.uk", "kk5.uk", "kk0.uk", "k5k.uk", "xmx.lat", "baba.lat"}
# 2-char names never issued via GitHub channel (infra/brand/abuse/occupied-service)
# NOTE: this list is advisory only; the server-side reserved/premium list
# is authoritative at grant time.
RESERVED_2 = {"s", "p", "ip", "mx", "ns", "tu", "go", "qq", "jd", "ai", "io",
              "uk", "cn", "us", "tv", "cc", "me", "co", "de", "eu", "un",
              "ww", "kk", "wt", "gh", "tg", "ok", "no", "id", "pw", "su"}
ABUSE_SUBSTR = ("qq", "jd", "gov", "pay", "sex", "porn", "bet", "casino")
NAME_RE = re.compile(r"^[a-z0-9]{2}$")
MAX_BYTES = 4096
FIELDS = {"domain", "suffix", "github_id", "github_login", "purpose", "agree_rules"}


def reject(msg):
    print(f"REJECT: {msg}"); return 1


def no_dupes(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate key {k}")
        obj[k] = v
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--author-id", required=True, type=int)
    ap.add_argument("--author-login", required=True)
    ap.add_argument("--changed-file", action="append", default=[])
    ap.add_argument("--account-age-days", type=int, default=-1)
    ap.add_argument("--existing-claims", default="")
    a = ap.parse_args()

    if len(a.changed_file) != 1:
        return reject("exactly one file per PR")
    rel = a.changed_file[0].replace("\\", "/")
    m = re.fullmatch(r"domains/([a-z0-9.]+)/([a-z0-9]{2})\.json", rel)
    if not m:
        return reject("path must be domains/<suffix>/<2-char>.json (lowercase)")
    suffix, name = m.groups()
    if suffix not in SUFFIXES:
        return reject("unknown suffix")
    # Double-char repeats (aa/bb/11..) and pure-digit pairs (00-99) are open
    # via this channel (2026-12-19); hard reserved names above still apply.
    if name in RESERVED_2 or any(w in name for w in ABUSE_SUBSTR):
        return reject("reserved name")

    root = os.path.realpath(a.root)
    path = os.path.realpath(os.path.join(root, rel))
    if not path.startswith(root + os.sep):
        return reject("path escapes repo")
    if os.path.islink(os.path.join(root, rel)) or not os.path.isfile(path):
        return reject("must be a regular file, not symlink")
    if os.path.getsize(path) > MAX_BYTES:
        return reject("file too large")
    raw = open(path, "rb").read()
    if b"\x00" in raw:
        return reject("binary content")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_dupes)
    except Exception as e:
        return reject(f"invalid JSON: {e}")
    if not isinstance(data, dict) or set(data) != FIELDS:
        return reject(f"fields must be exactly {sorted(FIELDS)}")
    if data["domain"] != name or data["suffix"] != suffix:
        return reject("domain/suffix must match file path")
    if not NAME_RE.match(str(data["domain"])):
        return reject("domain must be 2 chars [a-z0-9]")
    # Identity: numeric id is immutable; login is display-only but must match author
    if data["github_id"] != a.author_id or not isinstance(data["github_id"], int):
        return reject("github_id must equal PR author numeric id")
    if str(data["github_login"]).lower() != a.author_login.lower():
        return reject("github_login must equal PR author")
    # Purpose is arbitrary (井路 2026-12-18: 满180天尽量通过, 理由可以任意):
    # any non-empty text passes; only type/length/control chars are checked.
    # It is data-only (never executed, escaped on display server-side).
    purpose = data["purpose"]
    if not isinstance(purpose, str) or not (1 <= len(purpose.strip()) <= 500):
        return reject("purpose: any non-empty text (1-500 chars)")
    if re.search(r"[\x00-\x1f\x7f]", purpose):
        return reject("purpose: no control characters")
    if data["agree_rules"] is not True:
        return reject("agree_rules must be true")

    # One lifetime GitHub-channel 2-char per github_id (server rechecks atomically)
    if a.existing_claims and os.path.exists(a.existing_claims):
        claims = json.load(open(a.existing_claims))
        for c in claims:
            if c.get("github_id") == a.author_id:
                return reject("already claimed a 2-char via GitHub")
            if c.get("domain") == name and c.get("suffix") == suffix:
                return reject("name already claimed")

    # Account-age tiers: anti sockpuppet without shutting out real new devs
    if 0 <= a.account_age_days < 30:
        return reject("GitHub account under 30 days")
    if a.account_age_days < 180:
        print("MANUAL: account 30-179 days (or age unknown), human review")
        return 2
    print(f"PASS: {name}.{suffix} for github_id={a.author_id} (auto-eligible)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
