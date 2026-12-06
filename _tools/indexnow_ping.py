#!/usr/bin/env python3
"""Send URLs changed by a push to IndexNow (Bing, Yandex and other participating engines).

Usage: indexnow_ping.py <before-sha> <after-sha> [--dry-run]
Run by .github/workflows/indexnow.yml after every push to main. Reads the repository only.
Only pages and a few site-level files are submitted; images and tooling are ignored.
"""
import glob, json, os, re, subprocess, sys, urllib.request

HOST = "chapnin.org"
SITE = "https://" + HOST
ROOT_FILES = {"sitemap.xml", "llms.txt", "feed.xml"}
ZERO = "0" * 40


def find_key():
    for f in glob.glob("*.txt"):
        name = os.path.basename(f)[:-4]
        if re.fullmatch(r"[0-9a-f]{32}", name) and open(f, encoding="utf8").read().strip() == name:
            return name
    sys.exit("IndexNow key file not found in the repository root")


def to_url(path):
    if path in ROOT_FILES:
        return f"{SITE}/{path}"
    if path == "index.html":
        return SITE + "/"
    if path.endswith("/index.html") and not path.startswith(("_", ".")):
        return f"{SITE}/{path[:-len('index.html')]}"
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    before, after = args[0], args[1]
    if before == ZERO:
        before = after + "~1"
    out = subprocess.run(["git", "diff", "--name-only", before, after], capture_output=True, text=True, check=True).stdout
    urls = sorted({u for u in (to_url(p) for p in out.splitlines()) if u})
    if not urls:
        print("No page changes in this push; nothing to submit.")
        return
    key = find_key()
    print(f"{len(urls)} URL(s):")
    for u in urls:
        print("  " + u)
    if dry:
        print("Dry run: nothing sent.")
        return
    body = json.dumps({"host": HOST, "key": key, "keyLocation": f"{SITE}/{key}.txt", "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("IndexNow response:", r.status)
    except urllib.error.HTTPError as e:
        print("IndexNow error:", e.code, e.read().decode()[:300])
        sys.exit(1)


if __name__ == "__main__":
    main()
