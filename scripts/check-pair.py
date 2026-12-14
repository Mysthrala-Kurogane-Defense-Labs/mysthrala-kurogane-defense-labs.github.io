"""Verify reciprocal navigation and shared pricing after packaging both checkouts."""
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile


def check(ok, context):
    if not ok:
        raise ValueError(context)


def check_samples(folder, pages, domain):
    lang = "ES" if domain == "mkdl.jp" else "EU"
    assets = folder / "assets"
    for service, slug, count in (("RD", "respuesta", 5), ("OT", "ot-check", 4), ("SW", "software", 2)):
        base = f"MKDL-{service}-{lang}"
        page = pages[f"https://{domain}/muestra-{slug}.html"]
        check("descargas" in page.ids and f"/assets/{base}.zip" in page.links, base)
        with ZipFile(assets / f"{base}.zip") as kit:
            names = kit.namelist()
            check(kit.testzip() is None and len(set(names)) == len(names), base)
            guide = "LEEME.txt" if lang == "ES" else "IRAKURRI.txt"
            index = kit.read(guide).decode().splitlines()
            primary = []
            for name in names:
                if name == guide:
                    continue
                file = Path(name).name
                check(name in index and kit.read(name) == (assets / file).read_bytes(),
                      f"{base}: missing or outdated {name}")
                if not name.startswith("Anexos-ES/"):
                    check(f"/assets/{file}" in page.links, f"{base}: missing direct link to {file}")
                    primary.append(file)
            expected = {"RD": [".pdf", ".docx", ".txt", ".csv"], "OT": [".pdf", ".csv"],
                        "SW": [".pdf", ".csv", ".pdf"]}[service]
            check(Counter(Path(f).suffix for f in primary) == Counter(expected), base)
            register = next(f for f in primary if f.endswith(".csv"))
            content = (assets / register).read_text(encoding="utf-8-sig")
            rows = list(csv.reader(StringIO(content), delimiter=";"))
            check(len(rows) == count + 1 and all(len(r) == len(rows[0]) for r in rows), register)
            check(len(set(rows[0])) == len(rows[0]) and all(rows[0]), f"{register}: invalid headers")
            if service == "OT":
                check(rows[0][4] == ("Comprobaciones" if lang == "ES" else "Egiaztapenak"), register)
                check(all(row[6] == f"https://{domain}/assets/MKDL_Matriz_Sintetica.csv"
                          for row in rows[1:]), f"{register}: missing full matrix reference")
                check(all(row[7] == "Anexos-ES/MKDL_Matriz_Sintetica.csv" and row[7] in names
                          for row in rows[1:]), f"{register}: missing offline matrix")
                annexes = {n.removeprefix("Anexos-ES/") for n in names if n.startswith("Anexos-ES/")}
                check(annexes == {
                    "MKDL_Ejemplo_Informe_Gerencia.pdf", "MKDL_Matriz_Sintetica.csv",
                    "MKDL_Inventario_Sintetico.csv", "MKDL_Comprobaciones_Sinteticas.csv",
                    "MKDL_Evidencias_Sinteticas.csv", "MKDL_Catalogo_Recuperacion.csv",
                    "MKDL_Encargos_Proveedor.csv", "MKDL_Pliego_A02.pdf", "MKDL_Pliego_A04.pdf",
                    "A01/MKDL_Pliego_A01.pdf", "A01/MKDL_Catalogo_Proveedor.csv",
                    "Seguimiento/MKDL_Revision_Trimestral.csv",
                }, f"{base}: check the full report, provider briefs and tables")
                with ZipFile(assets / "MKDL_Encargo_A01.zip") as original:
                    for member in ("MKDL_Pliego_A01.pdf", "MKDL_Catalogo_Proveedor.csv"):
                        check(kit.read("Anexos-ES/A01/" + member) == original.read(member), member)
                matrix = (assets / "MKDL_Matriz_Sintetica.csv").read_text(encoding="utf-8-sig")
                source = csv.DictReader(StringIO(matrix), delimiter=";")
                for row, item in zip(rows[1:], source, strict=True):
                    check(row[1].split()[0] == item["ID"] and row[4] == item["Comprobaciones"], row[1])
                actions = {r[1].split()[0]: r[3] for r in rows[1:]}
                owners = assignments(assets / "MKDL_Catalogo_Recuperacion.csv")
                check(owners == assignments(assets / "MKDL_Catalogo_Proveedor.csv"),
                      "Provider and recovery catalogues disagree")
                counts = Counter(owners.values())
                check(counts.keys() <= actions.keys(), "Missing action for a catalogue item")
                amount = re.search(r"\b(\d+) (?:objetos|elementu\w*)\b", actions["A01"])
                check(amount and int(amount[1]) == counts["A01"], f"{register}: A01 object count")
                for code, criteria in actions.items():
                    references = set(re.findall(r"\bOR\d+\b", criteria))
                    check(all(owners.get(ref) == code for ref in references), f"{code}: wrong object")
                    if code == "A02":
                        check(references == {ref for ref, owner in owners.items() if owner == code}
                              and "A02.0" in criteria, f"{register}: incomplete support scope")


def assignments(path):
    rows = list(csv.DictReader(StringIO(path.read_text(encoding="utf-8-sig")), delimiter=";"))
    owners = {r["ID objeto"]: r["Pliego correspondiente"] for r in rows}
    check(len(owners) == len(rows) and owners, f"{path}: missing or duplicate objects")
    return owners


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
            check_samples(folder, pages, domain)

        for original in (sites["mkdl.jp"] / "assets").glob("MKDL_*"):
            twin = sites["mkdl.eus"] / "assets" / original.name
            check(original.read_bytes() == twin.read_bytes(), f"OT versions differ: {original.name}")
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
        print(target, len(pages), "pages: reciprocal links, emails, sitemaps, prices, images and kits OK")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("python scripts/check-pair.py <mkdl.jp> <mkdl.eus>")
    main(*map(Path, sys.argv[1:]))
