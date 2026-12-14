"""Verify reciprocal navigation and shared pricing after packaging both checkouts."""
from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree


def check(ok, context):
    if not ok:
        raise ValueError(context)


def main(es, eu):
    roots = {"mkdl.jp": es, "mkdl.eus": eu}
    parser = run_path(str(es / "scripts/package-site.py"))["Page"]
    prices = json.loads((es / "scripts/catalog/prices.json").read_text())
    expected = Counter(f"{amount:,}".replace(",", ".") for amount in prices.values())
    for target in ("_site", "_site-cloudflare"):
        sites = {domain: root / target for domain, root in roots.items()}
        pages = {}
        for domain, folder in sites.items():
            sitemap = ElementTree.parse(folder / "sitemap.xml")
            listed = {n.text for n in sitemap.findall(".//{*}loc")}
            public = set()
            for path in folder.glob("*.html"):
                slug = "/" if path.name == "index.html" else "/" + path.name
                url = "https://" + domain + slug
                page = parser()
                html = path.read_text(encoding="utf-8")
                page.feed(html)
                page.close()
                page.check_layout(path, domain)
                pages[url] = page
                if path.name != "404.html":
                    public.add(url)
                    links = [s for s in page.links if s.startswith("mailto:")]
                    check(links and all(urlsplit(s).path == "mysthrala@" + domain for s in links), url)
                if path.name in ("servicios.html", "zerbitzuak.html"):
                    amounts = Counter(re.findall(r"([\d.]+) €(?:-tik)? \+ (?:IVA|BEZa)", html))
                    check(amounts == expected, f"{url}: unexpected prices {amounts}")
            check(public == listed and public, f"{domain}: sitemap differs from the packaged pages")

        for url, page in pages.items():
            check(page.switch in pages and pages[page.switch].switch == url, f"{url}: broken language pair")
            if page.social:
                other = pages[page.switch].social
                check(other and page.social.path == other.path, f"{url}: wrong social topic")
                images = [(sites[u.netloc] / u.path.lstrip("/")).read_bytes() for u in (page.social, other)]
                check(images[0] != images[1], f"{url}: missing localized image")
            for link in page.links:
                u = urlsplit(link)
                if u.netloc not in sites:
                    continue
                dest = sites[u.netloc] / (unquote(u.path).lstrip("/") or "index.html")
                check(dest.is_file(), f"{url}: missing {link}")
                if u.fragment and dest.suffix == ".html":
                    check(unquote(u.fragment) in pages[f"https://{u.netloc}{u.path}"].ids,
                          f"{url}: missing fragment {link}")
        print(target, len(pages), "pages: reciprocal links, emails, sitemaps, prices and social images OK")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("python scripts/check-pair.py <mkdl.jp> <mkdl.eus>")
    main(*map(Path, sys.argv[1:]))
