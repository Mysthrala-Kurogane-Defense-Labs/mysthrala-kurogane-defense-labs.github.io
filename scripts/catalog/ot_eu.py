"""Basque edition of M-01. Keep existing public URLs and match the original case by ID."""

import csv
import json
import re
from html import escape
from io import BytesIO, StringIO
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import pypdfium2 as pdfium
from ot_content import block_html, chapters, industrial_followup, offline_styles, service_name, supplier_requests
from PIL import Image
from weasyprint import HTML

SOURCE = Path(__file__).parent
SERVICE = service_name("eu")
ORIGINALS = SOURCE.parents[1] / "assets"
# Canonical EU names where a short bilingual download was already available.
ALIASES = {
    "MKDL_Pliego_A01.pdf": "MKDL-A01-EU.pdf",
    "MKDL_Catalogo_Proveedor.csv": "MKDL-A01-EU.csv",
    "MKDL_Encargo_A01.zip": "MKDL-A01-EU.zip",
    "MKDL_Pliego_A04.pdf": "MKDL-A04-EU.pdf",
    "MKDL_Revision_Trimestral.csv": "MKDL-Jarraipena-EU.csv",
}
COLUMNS = {
    "Catalogo_Recuperacion": "Kasua;Objektuaren IDa;Aktiboa;Objektua;Aplikagarritasuna;Kokapena;Proposatutako zaintza;Estalduraren egoera;Iturriak;Hurrengo egiaztapena;Hornitzailea;Baldintza-agiria;Identifikatutako paketea;Berretsitako berrikuspena;Balioztatutako prozedura;Itxiera-egoera;Itxiera-froga;Itxiera-data",
    "Matriz_Sintetica": "Kasua;Ordena;ID;Ekintza;Lehentasuna;Arrazoia;Itxierarako proposatutako arduraduna;Parte-hartzaileak;Epea edo baldintza;Aurreikusitako baliabideak;Lana;Sarrerak;Mendekotasunak;Aurretiko baldintzak;Onarpena;Itxiera-froga;Leheneratzearen ondorengo itxiera;Egoera;Iturriak;Egiaztapenak;Izendatutako pertsona;Adostutako helburu-data;Itxiera-data;Jasotako froga;Hurrengo berrikuspena",
    "Inventario_Sintetico": "ID;Aktiboa;Eginkizuna;Mendekotasunak;Kasuko arduraduna;Muga",
    "Comprobaciones_Sinteticas": "ID;Egiaztapena;Egoera;Metodoa;Emaitza;Muga;Iturriak",
    "Evidencias_Sinteticas": "ID;Izenburua;Jatorria;Data;Fikziozko parte-hartzailea;Mota;Edukia;Zer frogatzen duen;Muga",
    "Encargos_Proveedor": "Kasua;ID;Enkargua;Hartzailea edo banaketa;Eskatutako lana;Abiapuntua;Eskatutako emaitza;Baimenak eta segurtasuna;Egoera",
}


def translation():
    entries = json.loads((SOURCE / "ot-eu.json").read_text("utf-8"))
    entries.update(
        {
            "FICTICIO": "FIKZIOZKOA",
            "Solicitud de presupuesto; no autoriza intervención": "Aurrekontu-eskaera. Ez du esku hartzeko baimenik ematen.",
        }
    )

    def local(value):
        if isinstance(value, dict):
            return {k: local(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [local(v) for v in value]
        if not re.search("[a-zA-Z]", value) or re.fullmatch(r"(?:(?:[AECSU]|AS|OR)\d{2}[ ,]*)+", value):
            return value
        # A new sentence in the original must be translated before it can ship.
        return entries[value]

    original = SimpleNamespace(**run_path(str(SOURCE.parent / "ot_check_case.py")))
    keys = (
        "VERSION NOTICE TITLE PURPOSE SUMMARY SCOPE METHOD EXCLUSIONS BUSINESS OBJECTIVES "
        "DELIVERY assets flow recovery followup acceptance actions checks evidence responses uncertainties"
    )
    case = SimpleNamespace(**{key: local(getattr(original, key)) for key in keys.split()})
    case.evidence_by_id = {e["id"]: e for e in case.evidence}
    return case, local(supplier_requests(original)), local


def rows(data):
    return list(csv.reader(StringIO(data.decode("utf-8-sig")), delimiter=";"))


def spreadsheets(case, local, table):
    for stem, columns in COLUMNS.items():
        name = f"MKDL_{stem}.csv"
        output = [columns.split(";")]
        for row in rows((ORIGINALS / name).read_bytes())[1:]:
            if stem == "Evidencias_Sinteticas":
                # Keep the fields separate until translated, even where a field itself contains '|'.
                fields = case.evidence_by_id[row[0]]["fields"]
                content = " | ".join(f"{key}: {value}" for key, value in fields)
                output.append([*local(row[:6]), content, *local(row[7:])])
            else:
                output.append(local(row))
        yield name, table(output)


def print_pdf(root, title, body, count):
    css = (SOURCE / "annex.css").read_text("utf-8").replace("Ejemplo ficticio", "Fikziozko adibidea")
    css = css.replace("{service}", SERVICE)
    html = (
        '<!doctype html><html lang="eu"><meta charset="utf-8">'
        '<meta name="author" content="MKDL"><title>' + escape(title) + "</title>"
        "<style>" + css + "</style><body><header>"
        '<img src="assets/mkdl-logo.svg" alt="MKDL"></header>' + body + "</body></html>"
    )
    doc = HTML(string=html, base_url=root.resolve().as_uri() + "/").render()
    if len(doc.pages) != count:
        raise ValueError(f"{title}: expected {count} pages, got {[list(p.anchors) for p in doc.pages]}")
    return doc.write_pdf(pdf_tags=True)


def previews(data):
    with pdfium.PdfDocument(data) as document:
        image = document[0].render(scale=1.8).to_pil().convert("RGB")
    buf = BytesIO()
    image.save(buf, format="PNG")
    yield "muestra-decision.png", buf.getvalue()
    for width in (384, 1072):
        resized = image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)
        buf = BytesIO()
        resized.save(buf, format="WEBP", lossless=True, method=6)
        yield f"muestra-decision-{width}.webp", buf.getvalue()


def complete_report(root, env, attachments, archive, table, worksheets):
    case, requests, local = translation()
    sections = chapters(case, local)
    for section in sections:
        section["html"] = "".join(block_html(block, case, "eu") for block in section["blocks"])
    parts = {"case": case, "sections": sections, "service": SERVICE}
    template = env.get_template("ot-full-eu.html")
    attachments.update(spreadsheets(case, local, table))
    columns = ["Ekintza", "Prozesua", "Hornitzailea", "Izendatutako pertsona", "Helburuko data",
               "Ixteko eskatutako froga", "Jasotako froga",
               "Hurrengo erabakia", "Egoera", "Itxiera-data", "Adostutako berrikuspen-data",
               "Aktiboa", "Objektuaren IDa", "Hurrengo barne-egiaztapena"]
    attachments["MKDL-Jarraipen-orria-EU.csv"] = table([columns] + [[""] * len(columns) for _ in case.actions])
    attachments["MKDL-A01-10S-EU.csv"] = table([columns, *industrial_followup("eu")])
    a02 = next(a for a in case.actions if a["id"] == "A02")
    brief = env.get_template("ot-a02-eu.html").render(action=a02, fields=requests["A02"])
    attachments["MKDL_Pliego_A02.pdf"] = print_pdf(root, SERVICE + " · A02 baldintza-agiria", brief, 1)
    for name, title, n, pages in (
        ("MKDL_Ejemplo_Informe_Gerencia.pdf", "Fikziozko kasu osoa", len(sections), 15),
        ("MKDL_Decisiones_y_Plan.pdf", "Erabakia eta baliabideak", 2, 2),
    ):
        body = template.render(case=case, sections=sections[:n], mode="print")
        attachments[name] = print_pdf(root, SERVICE + " · " + title, body, pages)
    attachments.update(previews(attachments["MKDL_Decisiones_y_Plan.pdf"]))
    attachments.update({old: attachments[new] for old, new in ALIASES.items()})
    standalone = {
        "muestra-ot-check.html": template.render(**parts, mode="offline").encode(),
        "IRAKURRI.txt": (SOURCE / "ot-offline-eu.txt").read_text("utf-8").replace("{service}", SERVICE).encode(),
    }
    for code, key in (("A01", "a01"), ("A02", "a02"), ("A04", "trial")):
        for ext, blob in zip(("docx", "txt"), worksheets[key], strict=True):
            standalone[f"assets/MKDL-{code}-EU.{ext}"] = blob
    for name, blob in offline_styles(ORIGINALS):
        standalone["assets/" + name] = blob
    for name in ("sample.css", "mkdl-logo.svg", "mkdl-icon.svg"):
        standalone["assets/" + name] = (root / "assets" / name).read_bytes()
    standalone.update(
        {
            "assets/" + name: data
            for name, data in attachments.items()
            if name not in ALIASES and name.endswith((".pdf", ".csv", ".zip"))
        }
    )
    attachments["MKDL_Muestra_Sintetica.zip"] = archive(standalone)
    return template.render(**parts, mode="web")
