#!/usr/bin/env python3
"""Export and validate the public site for GitHub Pages or Cloudflare.

Requires Python 3.11+. Only the selected generated directory is recreated;
source files and the other hosting target are left intact.
"""

import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit


SOURCE = Path(__file__).resolve().parents[1]
OUTPUT_NAMES = {"github": "_site", "cloudflare": "_site-cloudflare"}
PUBLIC_FILES = (
    "blog.html",
    "muestra-software.html",
    "contacto.html", "documentacion.html", "pruebas-software.html", "sobre-mkdl.html",
    "index.html", "404.html", "aviso-legal.html", "privacidad.html",
    "cookies.html", "accesibilidad.html", "security-policy.html",
    "muestra-ot-check.html", "muestra-respuesta.html", "detalle-servicio.html",
    "ot-check.html", "servicios.html", "favicon.ico", "CNAME", "robots.txt",
    "sitemap.xml", "llms.txt", "index.md", "security.txt", ".nojekyll",
)
PUBLIC_DIRECTORIES = ("assets", ".well-known")
CLOUDFLARE_FILES = ("_headers", "_redirects")


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.references = set()
        self.images = set()
        self.landmark = None
        self.brand_locations = []
        self.languages = {}
        self.lang = self.switch = self.social = None
        self.headings = 0
        self.email_off = False

    def handle_comment(self, data):
        if data in ("email_off", "/email_off"):
            require(self.email_off == data.startswith("/"), "Unbalanced email exclusion")
            self.email_off = not self.email_off

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            require(attrs["id"] not in self.ids, f"Duplicate HTML id: {attrs['id']}")
            self.ids.add(attrs["id"])
        self.links.extend(attrs[key] for key in ("href", "src") if key in attrs)
        for key in ("aria-labelledby", "aria-describedby"):
            self.references.update(attrs.get(key, "").split())
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag == "h1":
            self.headings += 1
        elif tag in ("header", "footer"):
            self.landmark = tag
        elif tag == "img":
            require("alt" in attrs, f"Missing alt text: {attrs['src']}")
            self.images.add(attrs["src"])
            if attrs["src"] == "/assets/mkdl-siglas.svg" and attrs["alt"] == "MKDL":
                self.brand_locations.append(self.landmark)
        elif tag == "link" and "hreflang" in attrs:
            self.languages[attrs["hreflang"]] = attrs["href"]
        elif tag == "meta" and attrs.get("property") == "og:image":
            self.social = urlsplit(attrs["content"])
        elif tag == "a":
            if attrs.get("href", "").startswith("mailto:"):
                require(self.email_off, "A public email link is missing the email_off exclusion")
            if "language" in attrs.get("class", "").split():
                self.switch = attrs["href"]

    def handle_endtag(self, tag):
        if tag == self.landmark:
            self.landmark = None

    def check_layout(self, path, domain):
        lang, other, counterpart = ("es", "eu", "mkdl.eus") if domain == "mkdl.jp" else ("eu", "es", "mkdl.jp")
        require(self.lang == lang and self.headings == 1, f"{path.name}: check page language and main heading")
        require(self.references <= self.ids, f"{path.name}: missing ARIA targets {self.references - self.ids}")
        require(not self.email_off, f"{path.name}: unclosed email exclusion")
        require(self.brand_locations == ["header", "footer"] and "/assets/mkdl-logo.svg" not in self.images,
                f"{path.name}: use the short MKDL logo in both header and footer")
        require(self.switch and self.switch.startswith(f"https://{counterpart}/"),
                f"{path.name}: missing language switch")
        if path.name != "404.html":
            page = "" if path.name == "index.html" else path.name
            require(self.languages == {lang: f"https://{domain}/{page}", other: self.switch},
                    f"{path.name}: check language alternates")
            require(self.social and self.social.scheme == "https" and self.social.netloc == domain
                    and self.social.path.startswith("/assets/"), f"{path.name}: invalid social image")
            self.links.append(self.social.path)


def validate(output):
    require((output / "assets/mkdl-logo.svg").is_file(), "Missing original MKDL artwork")
    require((output / "CNAME").read_text().strip() == "mkdl.jp", "CNAME must contain mkdl.jp")
    require(
        (output / "security.txt").read_bytes() == (output / ".well-known/security.txt").read_bytes(),
        "The two security.txt files must be identical",
    )
    security_email = "security@mkdl.jp"
    contacts = [line for line in (output / "security.txt").read_text(encoding="utf-8").splitlines()
                if line.lower().startswith("contact:")]
    require(contacts == [f"Contact: mailto:{security_email}"], "Check the security.txt reporting address")
    require(not (output / ".git").exists(), "Git metadata must not be published")
    require(not (output / ".github").exists(), "GitHub workflows must not be published")
    require(not any(path.is_symlink() for path in output.rglob("*")), "Symlinks must not be published")

    pages = {}
    domain = (output / "CNAME").read_text().strip()
    for path in output.glob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        page.close()
        page.check_layout(path, domain)
        if path.name == "security-policy.html":
            recipients = [urlsplit(link).path for link in page.links if link.startswith("mailto:")]
            require(recipients == [security_email], "Security reports must go to the security.txt contact")
        pages[path] = page
    for source, page in pages.items():
        for link in page.links:
            target = urlsplit(link)
            if (target.scheme or target.netloc) and target.netloc != domain:
                continue
            path = unquote(target.path)
            destination = (
                output / path.lstrip("/") if path.startswith("/")
                else source.parent / path if path else source
            ).resolve()
            label = f"{source.name}: {link}"
            require(destination.is_relative_to(output), f"Link escapes the public directory: {label}")
            if destination.is_dir():
                destination /= "index.html"
            require(destination.is_file(), f"Missing local link target: {label}")
            if target.fragment and destination in pages:
                require(unquote(target.fragment) in pages[destination].ids, f"Missing HTML fragment: {label}")
    return len(pages)


def package(target):
    manifest = json.loads((SOURCE / "scripts/catalog-manifest.json").read_text())
    for name, digest in manifest.items():
        require(hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() == digest,
                f"Regenerate both catalogs with scripts/catalog/build.py in mkdl.jp: {name}")
    # CLI choices and this fixed map prevent arbitrary output paths.
    output = SOURCE / OUTPUT_NAMES[target]
    articles = [name for name in manifest if re.fullmatch(r"blog-[a-z0-9]+(?:-[a-z0-9]+)*\.html", name)]
    public_files = (*PUBLIC_FILES, *articles)
    inputs = [SOURCE / name for name in public_files]
    for name in PUBLIC_DIRECTORIES:
        directory = SOURCE / name
        require(directory.is_dir() and not directory.is_symlink(), f"Invalid public directory: {name}")
        inputs.extend(directory.rglob("*"))
    if target == "cloudflare":
        hosting_directory = SOURCE / "cloudflare"
        require(hosting_directory.is_dir() and not hosting_directory.is_symlink(), "Invalid cloudflare directory")
        inputs.extend(SOURCE / "cloudflare" / name for name in CLOUDFLARE_FILES)
    for path in inputs:
        require(path.exists() and not path.is_symlink(), f"Missing file or forbidden symlink: {path}")

    require(not output.is_symlink(), f"Refusing to replace a symlink: {output}")
    if output.exists():
        require(output.is_dir(), f"Output path is not a directory: {output}")
        shutil.rmtree(output)
    output.mkdir()
    for name in public_files:
        shutil.copy2(SOURCE / name, output / name)
    for name in PUBLIC_DIRECTORIES:
        shutil.copytree(SOURCE / name, output / name, ignore=shutil.ignore_patterns('muestra-ot-check-evidencias') if name == 'assets' else None)
    if target == "cloudflare":
        for name in CLOUDFLARE_FILES:
            shutil.copy2(SOURCE / "cloudflare" / name, output / name)

    page_count = validate(output)
    public_assets = [
        path for path in output.rglob("*")
        if path.is_file() and path.name not in CLOUDFLARE_FILES
    ]
    print(f"Packaged {len(public_assets)} public files for {target} into {output}")
    print(f"Validated local links and fragments in {page_count} HTML pages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=OUTPUT_NAMES, default="github")
    package(parser.parse_args().target)
