"""Refresh data/scholar.json from the public Google Scholar profile.

Run weekly by .github/workflows/scholar.yml. Uses only the standard library.
If Scholar blocks the request or the page layout changes, the script leaves
the existing file untouched and exits 0, so the site keeps the last good numbers.
"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

PROFILE_ID = "nZpBEMcAAAAJ"
URL = f"https://scholar.google.com/citations?user={PROFILE_ID}&hl=en"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "scholar.json"


def warn(msg):
    # Shows as a yellow annotation on the workflow run instead of a failure.
    print(f"::warning::{msg}")


def parse(html):
    """Return (citations, hindex, i10index) from the 'Cited by' table, or None."""
    cells = re.findall(r'<td class="gsc_rsb_std">(\d+)</td>', html)
    if len(cells) < 6:
        return None
    # Table order: citations all/since, h-index all/since, i10-index all/since.
    return int(cells[0]), int(cells[2]), int(cells[4])


def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode("utf-8", "replace")
    except Exception as exc:  # network error, 429, CAPTCHA redirect, etc.
        warn(f"Could not fetch Google Scholar ({exc}); keeping existing numbers.")
        return 0

    stats = parse(html)
    if stats is None:
        warn("Cited-by table not found (blocked or layout changed); keeping existing numbers.")
        return 0

    citations, hindex, i10 = stats
    # Citations never drop much; a large drop means we parsed the wrong thing.
    if citations < 0.9 * old.get("citations", 0):
        warn(f"Parsed {citations} citations, far below {old['citations']}; keeping existing numbers.")
        return 0

    if (citations, hindex, i10) == (old.get("citations"), old.get("hindex"), old.get("i10index")):
        print("No change.")
        return 0

    new = {"citations": citations, "hindex": hindex, "i10index": i10,
           "updated": datetime.date.today().isoformat()}
    OUT.write_text(json.dumps(new, indent=2) + "\n")
    print(f"Updated: {new}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
