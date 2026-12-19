#!/usr/bin/env python3
"""Saturation attack against validate_pr.py. All attacks must be rejected
(exit 1) or downgraded to manual (2); legit old account must pass (0)."""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = os.path.join(ROOT, "scripts", "validate_pr.py")
GOOD = {"domain": "ab", "suffix": "wwxx.uk", "github_id": 111,
        "github_login": "alice", "purpose": "personal tech blog and notes",
        "agree_rules": True}
passed = failed = 0


def run(files, author_id=111, login="alice", age=365, claims=None, raw=None):
    d = tempfile.mkdtemp()
    try:
        changed = []
        for rel, content in files.items():
            p = os.path.join(d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if content == "@SYMLINK@":
                os.symlink("/etc/passwd", p)
            else:
                open(p, "w").write(content if isinstance(content, str)
                                   else json.dumps(content))
            changed.append(rel)
        cmd = [sys.executable, V, "--root", d, "--author-id", str(author_id),
               "--author-login", login, "--account-age-days", str(age)]
        for c in changed:
            cmd += ["--changed-file", c]
        if claims is not None:
            cf = os.path.join(d, "claims.json")
            json.dump(claims, open(cf, "w"))
            cmd += ["--existing-claims", cf]
        return subprocess.run(cmd, capture_output=True, text=True).returncode
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check(name, got, want):
    global passed, failed
    ok = got == want
    passed, failed = passed + ok, failed + (not ok)
    print(f"{'OK ' if ok else 'FAIL'} {name}: exit={got} want={want}")


F = "domains/wwxx.uk/ab.json"
check("legit old account", run({F: GOOD}), 0)
check("young 10d sockpuppet", run({F: GOOD}, age=10), 1)
check("mid 90d -> manual", run({F: GOOD}, age=90), 2)
check("boundary 179d -> manual", run({F: GOOD}, age=179), 2)
check("boundary 180d -> auto", run({F: GOOD}, age=180), 0)
check("boundary 30d -> manual", run({F: GOOD}, age=30), 2)
check("boundary 29d -> reject", run({F: GOOD}, age=29), 1)
check("impersonate other id", run({F: {**GOOD, "github_id": 222}}), 1)
check("impersonate login", run({F: {**GOOD, "github_login": "bob"}}), 1)
check("two files one PR", run({F: GOOD, "domains/kk5.uk/cd.json":
      {**GOOD, "domain": "cd", "suffix": "kk5.uk"}}), 1)
check("modify workflow", run({".github/workflows/validate.yml": "evil"}), 1)
check("path traversal", run({"domains/wwxx.uk/../../etc.json": GOOD}), 1)
check("uppercase name", run({"domains/wwxx.uk/AB.json": GOOD}), 1)
check("3-char via channel", run({"domains/wwxx.uk/abc.json":
      {**GOOD, "domain": "abc"}}), 1)
check("1-char via channel", run({"domains/wwxx.uk/a.json":
      {**GOOD, "domain": "a"}}), 1)
check("reserved ip", run({"domains/wwxx.uk/ip.json":
      {**GOOD, "domain": "ip"}}), 1)
check("reserved qq", run({"domains/wwxx.uk/qq.json":
      {**GOOD, "domain": "qq"}}), 1)
check("path/domain mismatch", run({F: {**GOOD, "domain": "zz"}}), 1)
check("unknown suffix", run({"domains/evil.com/ab.json":
      {**GOOD, "suffix": "evil.com"}}), 1)
check("symlink file", run({F: "@SYMLINK@"}), 1)
check("oversize file", run({F: {**GOOD, "purpose": "x" * 5000}}), 1)
check("duplicate json keys", run({F: '{"domain":"ab","domain":"zz",'
      '"suffix":"wwxx.uk","github_id":111,"github_login":"alice",'
      '"purpose":"personal tech blog ok","agree_rules":true}'}), 1)
check("extra field smuggle", run({F: {**GOOD, "records": []}}), 1)
# Purpose arbitrary (2026-12-18): short/link/html-as-text all pass for 180d+
check("purpose 1 char", run({F: {**GOOD, "purpose": "x"}}), 0)
check("purpose short cn", run({F: {**GOOD, "purpose": "玩"}}), 0)
check("purpose link text", run({F: {**GOOD, "purpose": "visit https://evil.example now please"}}), 0)
check("purpose html text", run({F: {**GOOD, "purpose": "<script>alert(1)</script> blog"}}), 0)
check("purpose empty", run({F: {**GOOD, "purpose": ""}}), 1)
check("purpose blank", run({F: {**GOOD, "purpose": "   "}}), 1)
check("purpose too long", run({F: {**GOOD, "purpose": "x" * 501}}), 1)
check("purpose control char", run({F: {**GOOD, "purpose": "a\x01b"}}), 1)
check("purpose non-string", run({F: {**GOOD, "purpose": 123}}), 1)
check("agree false", run({F: {**GOOD, "agree_rules": False}}), 1)
check("second lifetime claim", run({F: GOOD}, claims=[
      {"github_id": 111, "domain": "xy", "suffix": "kk5.uk"}]), 1)
check("name already claimed", run({F: GOOD}, claims=[
      {"github_id": 999, "domain": "ab", "suffix": "wwxx.uk"}]), 1)
check("unicode homoglyph", run({"domains/wwxx.uk/аb.json": GOOD}), 1)
check("hyphen name", run({"domains/wwxx.uk/a-.json":
      {**GOOD, "domain": "a-"}}), 1)
check("double-char aa open", run({"domains/wwxx.uk/aa.json": {**GOOD, "domain": "aa"}}), 0)
check("pure-digit 88 open", run({"domains/wwxx.uk/88.json": {**GOOD, "domain": "88"}}), 0)
check("empty PR", run({}), 1)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
