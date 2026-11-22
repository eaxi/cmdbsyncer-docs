#!/usr/bin/env python3
"""Log in to the sritd admin panel so SSH on web01 opens for this machine's IP.

sritd only lets SSH/SFTP through for an IP that logged in to admin.sritd.de.
`make deploy` calls this before the upload.

The password is not in git. It comes from SRITD_PASS in the environment or
from ~/.config/sritd.env (chmod 600), one line: SRITD_PASS='...'
SRITD_USER defaults to web8000.
"""
import http.cookiejar
import os
import sys
import urllib.parse
import urllib.request

URL = "https://admin.sritd.de/index.php"
ENV_FILE = os.path.expanduser("~/.config/sritd.env")


def load_env_file():
    """Read KEY='value' lines from ENV_FILE without overriding the environment."""
    if not os.path.exists(ENV_FILE):
        return
    with open(ENV_FILE, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep the 302 of the login: its Location tells success from failure."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    load_env_file()
    user = os.environ.get("SRITD_USER", "web8000")
    password = os.environ.get("SRITD_PASS")
    if not password:
        sys.exit(f"SRITD_PASS missing: set it or put it in {ENV_FILE}")

    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        NoRedirect,
    )
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]
    opener.open(URL, timeout=30).read()

    data = urllib.parse.urlencode({"usr": user, "pw": password}).encode()
    request = urllib.request.Request(URL, data=data, headers={"Referer": URL})
    try:
        response = opener.open(request, timeout=30)
        status, location = response.status, response.headers.get("Location", "")
    except urllib.error.HTTPError as err:
        status, location = err.code, err.headers.get("Location", "")

    if status == 302 and location and "/index.php" not in location:
        print("sritd login OK")
        return
    sys.exit(f"sritd login FAILED (status {status})")


if __name__ == "__main__":
    main()
