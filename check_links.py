"""Check site/index.html: every local file it names exists, every #id it names is on the page, and every web page it
links answers. Fails with the list of what does not. Run: uv run --no-project python check_links.py"""

import html.parser
import pathlib
import sys
import urllib.error
import urllib.request

SITE = pathlib.Path(__file__).parent / "site"
# These two refuse every script with 403 and open in a browser; any other status from them still fails.
REFUSES_SCRIPTS = ("https://digilent.com/", "https://www.crowdsupply.com/")


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("rel") == "preconnect":  # a host to connect to, not a page
            return
        if tag == "meta" and attrs.get("property") == "og:image":
            self.links.append(attrs.get("content") or "")
        self.links += [attrs[name] or "" for name in ("href", "src") if name in attrs]


def problem(url, ids):
    """What is wrong with one link, or ""."""
    if not url:
        return "empty"
    if url.startswith("mailto:"):
        return ""
    if url.startswith("#"):
        return "" if url[1:] in ids else "no such id on the page"
    if not url.startswith("https://"):
        return "" if (SITE / url).is_file() else "no such file in site/"
    request = urllib.request.Request(url, headers={"User-Agent": "fpgas.online front page link check"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return "" if response.status == 200 else f"status {response.status}"
    except urllib.error.HTTPError as error:
        return "" if error.code == 403 and url.startswith(REFUSES_SCRIPTS) else f"status {error.code}"
    except OSError as error:
        return str(error)


def main():
    page = Page()
    page.feed((SITE / "index.html").read_text(encoding="utf-8"))
    links = sorted(set(page.links))
    if not links:
        sys.exit("site/index.html has no links: the page was not read")
    bad = [f"{url!r}: {why}" for url in links if (why := problem(url, page.ids))]
    print(f"{len(links)} links checked, {len(bad)} bad")
    if bad:
        sys.exit("\n".join(bad))


if __name__ == "__main__":
    main()
