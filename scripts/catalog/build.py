"""Build the two static MKDL sites. Only authoring needs external packages."""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from weasyprint import HTML

from identity import render_identity
from ot_content import service_name
from purchase import build_terms
from samples import INPUTS as SAMPLE_INPUTS, build_samples, reviewed_samples, report as make_report

SOURCE = Path(__file__).resolve().parent
ENV = Environment(loader=FileSystemLoader(SOURCE), autoescape=True, undefined=StrictUndefined,
                  trim_blocks=True, lstrip_blocks=True)
DOMAINS = {"es": "https://mkdl.jp", "eu": "https://mkdl.eus"}
REVISION = "20261214"
# The legal notice and the supplier sheet must identify the same professional.
PROVIDER = {
    "name": "Unai Kalista Urzainqui Perez",
    "tax_id": "44344097M",
    "address": "C/ Santa Ana Kalea 18, 5 iz, 20870 Elgoibar, Gipuzkoa, España",
}
LEGAL = ("aviso-legal", "privacidad", "cookies", "accesibilidad", "security-policy")
# List intentional inputs, so editor backups never become publication dependencies.
CATALOG_INPUTS = {
    *SAMPLE_INPUTS, "downloads.html", "purchase.py", "purchase-es.json", "purchase-eu.json", "annex.css",
    "weekly-es.json", "weekly-eu.json",
    "build.py", "identity.py", "requirements.txt", "prices.json", "style.css", "print.css",
    "blog.html", "blog.json", "layout.html", "home.html", "case.html", "bio.html", "catalog.html", "questions.html",
    "contact.html", "info.html", "report.html", "ot-report.html", "software.html", "print.html",
}
for lang in DOMAINS:
    CATALOG_INPUTS.update((f"{lang}.json", f"resources-{lang}.md"))
    CATALOG_INPUTS.update(f"{lang}/{name}.html" for name in (*LEGAL, "detalle-servicio", "muestra-respuesta"))
ROUTES = {
    "home": ("", "", "Inicio", "Hasiera"),
    "services": ("servicios", "zerbitzuak", "Servicios y precios", "Zerbitzuak eta prezioak"),
    "documents": ("documentacion", "dokumentazioa", "Revisión documental", "Dokumentuen berrikuspena"),
    "ot": ("ot-check", "ot-check", service_name("es"), service_name("eu")),
    "software": ("pruebas-software", "segurtasun-probak", "Pruebas de software", "Software-probak"),
    "blog": ("blog", "bloga", "Blog", "Bloga"),
    "about": ("sobre-mkdl", "guri-buruz", "Sobre MKDL", "MKDLri buruz"),
    "contact": ("contacto", "kontaktua", "Contacto", "Kontaktua"),
}
for slug, es, eu in [
    ("detalle-servicio", "Condiciones de la revisión documental", "Dokumentuen berrikuspenaren baldintzak"),
    ("muestra-respuesta", "Respuesta a un cliente", "Bezeroarentzako erantzuna"),
    ("muestra-ot-check", "Plan de mantenimiento", "Mantentze-plana"),
    ("muestra-software", "Informe de software", "Software-txostena"),
    ("aviso-legal", "Aviso legal", "Lege-oharra"),
    ("privacidad", "Privacidad", "Pribatutasuna"),
    ("cookies", "Cookies", "Cookieak"),
    ("accesibilidad", "Accesibilidad", "Irisgarritasuna"),
    ("security-policy", "Seguridad", "Segurtasuna"),
    ("404", "Página no encontrada", "Ez dugu orria aurkitu"),
]:
    key = {"detalle-servicio": "terms", "muestra-respuesta": "response",
           "muestra-ot-check": "report", "muestra-software": "example"}.get(slug, slug)
    ROUTES[key] = (slug, slug, es, eu)

PRODUCTS = {"documents": ("documents",), "ot": ("start", "industrial", "follow"),
            "software": ("assessment", "test", "extended", "verify")}
PARENTS = {"terms": "documents", "response": "documents", "report": "ot", "example": "software"}
IMAGES = {"documents": "evidencias-social", "ot": "ot", "software": "software",
          "services": "services", "contact": "contact"}
def load_posts():
    posts = {}
    networks = {"LinkedIn": r"https://(?:www\.)?linkedin\.com/(?:posts|feed/update)/\S+",
                "X": r"https://x\.com/[A-Za-z0-9_]+/status/[0-9]+(?:\?\S*)?"}
    entries = json.loads((SOURCE / "blog.json").read_text(encoding="utf-8"))
    for entry in sorted(entries, key=lambda item: item["date"], reverse=True):
        day = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        slug = entry["slug"]
        key = "blog-" + slug
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or key in posts or day.isoformat() != entry["date"]:
            raise ValueError(f"Invalid blog slug or date: {slug}")
        for network, link in entry.get("social", {}).items():
            if network not in networks or not re.fullmatch(networks[network], link):
                raise ValueError(f"Invalid social link: {slug}")
        if "source" in entry:
            source = entry["source"]
            if (not isinstance(source, dict)
                    or not isinstance(source.get("url"), str)
                    or not re.fullmatch(r"https://[a-zA-Z0-9.-]+/\S*", source.get("url", ""))
                    or not all(isinstance(source.get(lang), str) and source[lang].strip() for lang in DOMAINS)):
                raise ValueError(f"Invalid article source: {slug}")
        for lang in DOMAINS:
            article = entry[lang]
            sections = article["sections"]
            if not isinstance(sections, list) or not sections:
                raise ValueError(f"Missing sections: {slug}/{lang}")
            fields = [article["title"], article["summary"]]
            for section in sections:
                fields.extend((section["heading"], section["text"]))
            if not all(isinstance(value, str) and value.strip() for value in fields):
                raise ValueError(f"Incomplete post: {slug}/{lang}")
        posts[key] = entry
    return posts


POSTS = load_posts()
for post_key, post in POSTS.items():
    ROUTES[post_key] = (post_key, post_key, post["es"]["title"], post["eu"]["title"])
    PARENTS[post_key] = "blog"

URLS = {lang: {k: ("/" + v[i] + ".html") if v[i] else "/" for k, v in ROUTES.items()}
        for i, lang in enumerate(DOMAINS)}


def read(name):
    return (SOURCE / name).read_text(encoding="utf-8")


def grouped(value):
    return f"{value:,}".replace(",", ".")


def money(value):
    return grouped(value) + " €"


def catalog_data(data, t):
    prices = json.loads(read("prices.json"))
    totals = {k: grouped(prices[v] + prices["verify"]) for k, v in
              [("small", "test"), ("large", "extended")]}
    amounts = {k: money(v) + t(" + IVA", " + BEZa") for k, v in prices.items()}
    services = []
    for i, (key, keys) in enumerate(PRODUCTS.items()):
        title, lead, rows = data["groups"][i]
        offers = [dict(id=sku, name=n, duration=d, text=p,
                       price=amounts[sku] if sku != "documents" else
                       t("Desde " + amounts[sku], money(prices[sku]) + "-tik + BEZa"))
                  for sku, (n, d, p) in zip(keys, rows, strict=True)]
        details = [(h, p.format(**totals)) for h, p in data["details"][i]]
        start = offers[0]["price"]
        if key == "software":
            start = t("Desde " + start, money(prices["assessment"]) + "-tik + BEZa")
        services.append(dict(key=key, title=title, lead=lead, details=details, rows=offers,
                             slug=t(ROUTES[key][0], ROUTES[key][1]),
                             start=start,
                             terms=data["notes"][i], anchor=["documentacion", "ot", "software"][i],
                             sample=["response", "report", "example"][i], result=data["choices"][i].get("result", lead)))
    return amounts, services


def report_sections(fragment):
    """Split the flat sections shared by the standalone ES and EU reports."""
    intro, first, rest = fragment.partition('<section ')
    if not first:
        raise ValueError("Missing OT report")
    chapters = []
    while first:
        header, closing, rest = rest.partition('</section>')
        match = re.fullmatch(r'aria-labelledby="([^"]+)">\s*<h2 id="\1">([^<]+)</h2>(.*)', header, re.S)
        if not closing or not match:
            raise ValueError("Unexpected OT chapter structure")
        chapters.append(match.groups())
        tail, first, rest = rest.partition('<section ')
        if first and tail.strip():
            raise ValueError("Unexpected content between OT chapters")
    intro = intro.replace("<h1>", '<p class="report-title">').replace("</h1>", "</p>")
    # The PDF is already linked in the download panel. Keep the offline ZIP.
    intro = re.sub(r'<a href="assets/MKDL_Ejemplo_Informe_Gerencia.pdf"[^>]*>[^<]+</a>', '', intro)
    return intro, chapters, tail


def build(root, lang, cases):
    def t(es, eu):
        return eu if lang == "eu" else es

    data = json.loads(read(lang + ".json"))
    prices, services = catalog_data(data, t)
    names = {k: t(v[2], v[3]) for k, v in ROUTES.items()}
    urls, base = URLS[lang], DOMAINS[lang]
    email = "mysthrala@" + base[8:]
    pdf = "/assets/" + t("MKDL-Servicios", "MKDL-Zerbitzuak") + ".pdf"
    generated = set()

    def save(name, value):
        generated.add(name)
        if isinstance(value, str):
            value = (value.strip() + "\n").encode()
        (root / name).write_bytes(value)

    # Resolve the original from this generator even when writing to two fresh checkouts.
    motor = "assets/motor-m01.webp"
    original = SOURCE.parents[1] / motor
    image = original.read_bytes()
    if (root / motor).resolve() == original:
        generated.add(motor)
    else:
        save(motor, image)
    for name, blob in render_identity(root / "assets", data["cards"], lang):
        save("assets/" + name, blob)
    save("assets/catalog.css", read("style.css"))
    css_version = hashlib.sha256((root / "assets/catalog.css").read_bytes()).hexdigest()[:12]
    worksheets = build_terms(root, lang, t, save)
    supplier = f"/assets/MKDL-HOM-{lang.upper()}.pdf"
    card = data["supplier"]
    card["pages"][0]["lead"] = (
        f'{PROVIDER["name"]} · {t("NIF", "IFZ")} {PROVIDER["tax_id"]}. '
        f'{PROVIDER["address"]}. {email}'
    )
    save(supplier[1:], make_report(root, ENV, lang, base, t("Datos de MKDL", "MKDLren datuak"), card))
    downloads = build_samples(root, ENV, lang, DOMAINS, t, save, worksheets, cases)
    weekly = "/assets/" + t("MKDL-Ofertas-v2.pdf", "MKDL-Eskaintzak.pdf")
    values = json.loads(read("prices.json"))
    parts = {**values, "step": values["test"] - values["assessment"],
             "extra": values["extended"] - values["test"],
             "small": values["test"] + values["verify"], "large": values["extended"] + values["verify"]}
    amounts = {key: money(value) for key, value in parts.items()}
    for sku in PRODUCTS["ot"]:
        euros, remainder = divmod(values[sku], 2)
        amounts["half_" + sku] = grouped(euros) + (",50 €" if remainder else " €")
    source = read(f"weekly-{lang}.json")
    # Keep the currency sign with its amount in narrow PDF table cells.
    schedule = json.loads(re.sub(r"\{([a-z_]+)\}", lambda m: amounts[m[1]].replace(" €", "\u00a0€"), source))
    schedule["date"] = email
    save(weekly[1:], make_report(root, ENV, lang, base, t("Ejemplos ficticios", "Fikziozko adibideak"), schedule))
    common = dict(lang=lang, t=t, other=t("eu", "es"), urls=urls, base=base, names=names,
                  data=data, services=services, prices=prices, pdf=pdf, address=email, css_version=css_version,
                  extended_total=amounts["large"] + t(" + IVA", " + BEZa"),
                  legal=LEGAL, revision=REVISION, weekly=weekly, cases=list(zip(("proveedores", "copias", "comprador"),
                                                               data["cases"], strict=True)))
    def enquiry(page):
        subject = "MKDL | " + names[page] + t(" | Consulta", " | Kontsulta")
        body = data["mail"].get(PARENTS.get(page, page), data["mail"]["general"])
        return "mailto:" + email + "?subject=" + quote(subject) + "&body=" + quote(
            "\r\n".join(body + [data["mail"]["warning"]]))

    products = {s["key"]: s for s in services}
    common["service_mailtos"] = {key: enquiry(key) for key in products}
    for key, url in urls.items():
        template = "info.html"
        kind = "standard"
        parent = PARENTS.get(key)
        current = products.get(key)
        title, desc = names[key], data["descriptions"].get(key, names[key] + " · MKDL · Elgoibar")
        if key == "home":
            template, kind = "home.html", "home"
            title = t("Ciberseguridad industrial en Elgoibar", "Industria-zibersegurtasuna Elgoibarren")
            desc = data["lead"]
        elif key == "blog" or key in POSTS:
            template, kind = "blog.html", "reading"
            desc = POSTS[key][lang]["summary"] if key in POSTS else t(
                "Analizamos las noticias de ciberseguridad industrial y explicamos qué conviene revisar en tu taller.",
                "Industria-zibersegurtasuneko albisteak aztertu eta zure lantegian zer berrikusi komeni den azaltzen dugu.")
        elif current or key == "services":
            template = "catalog.html"
            if current:
                title, desc, parent = current["title"], current["lead"], "services"
        elif key in ("terms", "response", *LEGAL):
            kind = "reading"
            template = lang + url
        elif key in ("report", "example"):
            template = "report.html" if key == "report" else "software.html"
            kind = "reading"
            title = data["examples"][key]
        elif key in ("contact", "about"):
            desc = data[key]
        if key in LEGAL:
            parent = "home"
            kind = "reading legal"
        alternates = {l: d + URLS[l][key] for l, d in DOMAINS.items()}
        html = ENV.get_template("layout.html").render(
            **common, key=key, kind=kind, template=template, current=current, parent=parent,
            sample=downloads.get(key), trial=downloads["report"], documents=downloads["response"],
            provider=PROVIDER, supplier=supplier,
            alternates=alternates, title=title, desc=desc, mailto=enquiry(key),
            image=IMAGES.get(PARENTS.get(key, key), "social-preview"),
            posts=POSTS, post=POSTS.get(key),
            show_contact=key not in POSTS and key not in ("blog", *LEGAL, "404", "contact"),
            listings=[current] if current else services,
            report=report_sections(downloads["report"]["full_html"] if lang == "eu" else
                                   read("ot-report.html")) if key == "report" else None)
        # Preserve readable mail addresses with a strict no-script policy behind Cloudflare.
        html = re.sub(r'<a\b[^>]*href="mailto:[^"]*"[^>]*>.*?</a>',
                      r'<!--email_off-->\g<0><!--/email_off-->', html, flags=re.S)
        html = "\n".join(line.rstrip() for line in html.splitlines())
        save(url[1:] or "index.html", html)

    links = [f"- [{names[k]}]({base}{v})" for k, v in urls.items() if k != "404"]
    intro = [f"# MKDL · {names['services']}", email, data["status"],
             "\n".join(links + [f"- [PDF]({base}{pdf})"])]
    for s in services:
        intro.extend(["## " + s["title"], s["lead"], "\n".join(
            f"- {r['name']} · {r['price']} · {r['duration']} · {r['text']}" for r in s["rows"]), s["terms"]])
    intro.append(f"- [{t('Presupuestos por semanas', 'Aurrekontuak asteka')}]({base}{weekly})")
    markdown = "\n\n".join(intro)
    save("index.md", markdown)
    labels = {"response": t("Informe interno para gerencia", "Zuzendaritzarako barne-txostena"),
              "report": names["ot"] + t(" · Resumen y plan", " · Laburpena eta plana"),
              "example": names["example"]}
    kits = {"response": t("Paquete completo con informe interno para el taller",
                          "Tailerrerako barne-txostena duen pakete osoa"),
            "report": names["ot"] + t(" con anexos", " eranskinekin"),
            "example": t("Software con registro y adenda opcional",
                         "Softwarea, erregistroa eta aukerako eranskina")}
    samples = [f"- [{labels[k]} · PDF]({base}{v['pdf']}) · [{kits[k]} · ZIP]({base}{v['zip']})"
               for k, v in downloads.items()]
    draft = t("Borrador para el comprador pendiente de revisión de gerencia",
              "Zuzendaritzak berrikusteko erantzun-zirriborroa")
    samples.insert(1, f"- [{draft} · DOCX]({base}{downloads['response']['word']})")
    save("llms.txt", "\n\n".join((markdown, t("## Casos ficticios", "## Fikziozko kasuak"),
                                   "\n".join(samples), read("resources-" + lang + ".md"))))
    locations = "\n".join(f"  <url><loc>{base}{u}</loc></url>" for k, u in urls.items() if k != "404")
    save("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + locations + "\n</urlset>")

    document = ENV.get_template("print.html").render(**common, css=read("print.css"))
    pages = HTML(string=document, base_url=root.resolve().as_uri() + "/").render()
    if len(pages.pages) != 4:
        raise ValueError(f"{lang}: review overflow before publishing the four-page catalog")
    for i, sheet in enumerate(pages.pages, 1):
        gap = sheet.anchors[f"foot-{i}"][1] - sheet.anchors[f"end-{i}"][1]
        print(lang, "catalog", i, "clearance", round(gap * 25.4 / 96, 1))
        if gap < 12:
            raise ValueError(f"{lang} catalogue overlaps the footer on page {i}")
    save(pdf[1:], pages.write_pdf(pdf_tags=True))
    if lang == "es":
        generated.update(("scripts/ot_check_case.py", "scripts/render_complete_sample.py", "scripts/build-sample.py"))
        generated.update("scripts/catalog/" + name for name in CATALOG_INPUTS)
    generated.update(("assets/fonts/OFL.txt", "assets/sample.css", "assets/site.css", "assets/mkdl-icon.svg",
                      "assets/mkdl-logo.svg", "assets/fonts/Barlow-Regular.ttf",
                      "assets/fonts/Barlow-SemiBold.ttf", "assets/kalista-portrait.webp"))
    hashes = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in generated}
    save("scripts/catalog-manifest.json", json.dumps(hashes, indent=2, sort_keys=True))
    print(lang, len(urls), "pages,", len(hashes), "manifest entries")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("python build.py <mkdl.jp> <mkdl.eus>")
    # fontTools otherwise writes the current time into each embedded font subset.
    published = datetime.strptime(REVISION, "%Y%m%d").replace(tzinfo=timezone.utc)
    os.environ.setdefault("SOURCE_DATE_EPOCH", str(int(published.timestamp())))
    roots = dict(zip(DOMAINS, map(Path, sys.argv[1:]), strict=True))
    for language, checkout in roots.items():
        if (checkout / "CNAME").read_text().strip() != DOMAINS[language][8:]:
            sys.exit(f"Wrong checkout: {checkout}")
    samples = reviewed_samples(roots)
    for language, checkout in roots.items():
        build(checkout, language, samples[language])
