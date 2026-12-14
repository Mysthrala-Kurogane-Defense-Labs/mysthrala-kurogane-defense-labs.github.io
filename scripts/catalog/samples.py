"""Author the three synthetic deliveries and their public downloads."""
import csv
import hashlib
import json
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from resvg_py import svg_to_bytes
from weasyprint import HTML

from ot_eu import ALIASES, complete_report
from purchase import archive, commercial_files

SOURCE = Path(__file__).parent
INPUTS = {"ot_content.py", "ot_eu.py", "ot-eu.json", "ot-full-eu.html", "ot-a02-eu.html", "ot-offline-eu.txt",
          "annex-es.json", "annex-eu.json", "supplier-eu.csv", "tracking-eu.csv",
          "samples.py", "samples.html", "samples.css", "samples-es.json", "samples-eu.json"}
# Keep the provider's A01 brief with its own catalogue. Exclude the separate
# quarterly scenario from the initial evidence set.
OT_ANNEXES = (
    "MKDL_Ejemplo_Informe_Gerencia.pdf", "MKDL_Matriz_Sintetica.csv",
    "MKDL_Inventario_Sintetico.csv", "MKDL_Comprobaciones_Sinteticas.csv",
    "MKDL_Evidencias_Sinteticas.csv", "MKDL_Catalogo_Recuperacion.csv",
    "MKDL_Encargos_Proveedor.csv", "MKDL_Pliego_A02.pdf", "MKDL_Pliego_A04.pdf",
    "MKDL_Pliego_A01.pdf", "MKDL_Catalogo_Proveedor.csv", "MKDL_Revision_Trimestral.csv",
)
OT_FILES = (*OT_ANNEXES, "MKDL-A01-10S-ES.csv", "MKDL-Seguimiento-ES.csv", "muestra-decision.png", "muestra-decision-384.webp", "muestra-decision-1072.webp", "MKDL_Decisiones_y_Plan.pdf", "MKDL_Muestra_Sintetica.zip",
             "MKDL_Encargo_A01.zip")
OT_SOURCES = sorted(["scripts/ot_check_case.py", "scripts/catalog/ot-report.html",
                     *("assets/" + name for name in OT_ANNEXES if name.endswith(".csv"))])


def reviewed_samples(languages):
    """Block stale translations before either site is written, including date-only changes."""
    root = SOURCE.parents[1]
    revision = hashlib.sha256()
    for path in OT_SOURCES:
        revision.update(hashlib.sha256((root / path).read_bytes()).digest())
    cases = {}
    for lang in languages:
        cases[lang] = json.loads((SOURCE / f"samples-{lang}.json").read_text("utf-8"))
        if cases[lang]["report"]["reviewed_ot_sha256"] != revision.hexdigest():
            raise ValueError(f"{lang}: OT case changed. Rebuild the annexes, reconcile both summaries "
                             f"and their closure criteria against the sources, then record "
                             f"reviewed_ot_sha256 in each translation. Current inputs: {revision.hexdigest()}")
    return cases


def table(rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream, delimiter=";", lineterminator="\n")
    for row in rows:
        if len(row) != len(rows[0]) or any(c.lstrip().startswith(("=", "+", "-", "@")) for c in row):
            raise ValueError(f"Invalid sample row: {row}")
        writer.writerow(row)
    return stream.getvalue().encode("utf-8-sig")


def register(case, t, fiction, domain):
    software = "summary" in case
    references = t("Evidencia", "Froga") if software else t("Comprobaciones", "Egiaztapenak")
    columns = [t("Caso", "Kasua"), *case["columns"], references,
               t("Estado inicial", "Hasierako egoera"), t("Persona asignada", "Izendatutako pertsona"),
               t("Fecha acordada", "Adostutako data"), t("Evidencia de cierre", "Amaierako froga"),
               t("Resultado y fecha", "Emaitza eta data")]
    if software:
        columns[2:2] = [t("Observación", "Oharra"), t("Prioridad", "Lehentasuna")]
    else:
        columns[3] = t("Plan abreviado · Condición de cierre", "Plan laburtua · Amaitzeko irizpidea")
        columns.insert(6, t("Condiciones completas · Matriz en castellano",
                            "Baldintza guztiak · Matrizea euskaraz"))
        columns.insert(7, t("Ruta de la matriz en el ZIP", "Matrizearen bidea ZIP fitxategian"))
    rows = [columns]
    for i, (action, evidence, status) in enumerate(zip(
            case["actions"], case["evidence"], case["pending"], strict=True)):
        row = [fiction + " · " + case["ref"], *action, evidence, status, "", "", "", ""]
        if software:
            row[2:2] = [case["summary"][i], case["priority"][i]]
        else:
            row.insert(6, domain + "/assets/MKDL_Matriz_Sintetica.csv")
            row.insert(7, t("Anexos-ES/", "Eranskinak-EU/") + "MKDL_Matriz_Sintetica.csv")
            if action[0].split()[0] == "A02":
                row[3] = case["immediate"] + " " + row[3]
        rows.append(row)
    return table(rows)


def coverage_register(extra, t, fiction):
    """Keep both observations and the subsequent decision tied to the same lot."""
    first, follow = extra["coverage"], extra["coverage_follow"]
    initial = first["pages"][0]["blocks"]
    reviewed = follow["pages"][0]["blocks"]
    if first["ref"] != follow["ref"]:
        raise ValueError("Mismatched case references in the two-module sample")
    rows = [[t("Caso", "Kasua"), t("Código", "Kodea"), t("Módulo", "Modulua"),
             t("Fecha inicial", "Hasierako data"), t("Evidencia inicial", "Hasierako froga"),
             t("Decisión inicial", "Hasierako erabakia"), t("Criterio", "Irizpidea"),
             t("Fecha de comprobación", "Egiaztapen-data"), t("Nueva evidencia", "Froga berria"),
             t("Resultado", "Emaitza"), t("Estado tras la revisión", "Berrikuspenaren ondoko egoera"),
             t("Cotejo interno", "Barne-alderaketa"), t("Evidencia aportada por", "Froga aurkeztu duena"),
             t("Verificado por", "Egiaztatu duena"), t("Firma de la adenda", "Eranskinaren sinatzailea"),
             t("Responsable de corrección", "Zuzenketaren arduraduna"), t("Fecha objetivo", "Helburu-data"),
             t("Decisión de envío", "Bidaltzeko erabakia"),
             t("Responsable del envío", "Bidalketaren arduraduna"),
             t("Fecha de decisión", "Erabakiaren data")]]
    for before, after in zip(initial[0][1][1:], reviewed[0][1][1:], strict=True):
        code, decision = before[2].split(" · ", 1)
        if before[0] != after[0]:
            raise ValueError(f"{code}: the verification refers to a different module")
        if code == "C-01":
            owner = deadline = t("No procede", "Ez dagokio")
            criterion = t("La ficha del lote identifica R4.", "Lotearen fitxan R4 ageri da.")
            status = t("Ficha conforme. No autoriza el envío.", "Fitxa zuzena da. Ez du bidalketa baimentzen.")
        elif code == "C-02":
            owner, deadline = t("Producto", "Produktu-taldea"), t("11/12/2026", "2026/12/11")
            criterion = initial[1][1]
            status = reviewed[1][0] + ". " + reviewed[2][1]
        else:
            raise ValueError(f"Unknown control {code}")
        rows.append([fiction + " · " + first["ref"], code, before[0], first["date"], before[1],
                     decision, criterion, follow["date"], after[1], after[2], status,
                     t("Calidad del fabricante", "Kalitate-taldea (fabrikatzailea)"),
                     t("Producto", "Produktu-taldea"), t("Equipo de MKDL", "MKDLko taldea"),
                     t("Persona designada por MKDL", "MKDLk izendatutako pertsona"), owner, deadline, "", "", ""])
    return table(rows)


def letter(case, lang, fiction, attachment, assets):
    """Build the Word and plain text drafts from the same message."""
    data = case["letter"]
    doc = Document()
    meta = doc.core_properties
    meta.title, meta.author, meta.last_modified_by = data["title"], "MKDL", "MKDL"
    meta.subject, meta.comments = fiction, ""
    meta.created = meta.modified = datetime(2026, 11, 26)
    meta.language = lang
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(22)
    section.top_margin, section.bottom_margin = Mm(19), Mm(22)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(12)
    normal.font.color.rgb = RGBColor.from_string("191A2D")
    normal.paragraph_format.line_spacing = 1.18
    normal.paragraph_format.space_after = Pt(11)
    doc.styles.element.find(".//" + qn("w:lang")).set(qn("w:val"), lang + "-ES")
    image = svg_to_bytes(svg_string=(assets / "mkdl-logo.svg").read_text("utf-8"), width=900)
    shape = doc.add_picture(BytesIO(image), width=Mm(56))
    shape._inline.docPr.set("descr", "MKDL")
    stamp = f"{fiction}   /   {case['ref']}   /   {case['date']}"
    tag = doc.add_paragraph().add_run(stamp)
    tag.bold, tag.font.size = True, Pt(10)
    tag.font.color.rgb = RGBColor.from_string("5030A4")
    heading = doc.add_heading(data["title"], level=1)
    heading.paragraph_format.space_before = Pt(3)
    heading.runs[0].font.color.rgb = RGBColor.from_string("191A2D")
    heading.runs[0].font.size = Pt(21)
    doc.add_paragraph(data["warning"])
    lines = [stamp, data["title"], data["warning"], ""]
    for label, item in data["fields"]:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.add_run(label + "  ").bold = True
        paragraph.add_run(item)
        lines.append(label + "  " + item)
    for i, text in enumerate([*data["body"], data["questions"], data["closing"]]):
        paragraph = doc.add_paragraph(text)
        if i == 0:
            paragraph.paragraph_format.space_before = Pt(14)
        lines.extend(["", text])
    tail = data["attachment"] + "  ·  " + attachment
    note = doc.add_paragraph().add_run(tail)
    note.font.size = Pt(10.5)
    note.font.color.rgb = RGBColor.from_string("5030A4")
    footer = section.footer.paragraphs[0].add_run("MKDL   /   " + stamp)
    footer.font.size = Pt(9)
    footer.font.color.rgb = RGBColor.from_string("47445B")
    buf = BytesIO()
    doc.save(buf)
    with ZipFile(buf) as src:
        word = archive({name: src.read(name) for name in src.namelist()})
    return word, "\n".join([*lines, "", tail, ""]).encode()


def report(root, env, lang, domain, fiction, case):
    html = env.get_template("samples.html").render(
        **case, css=(SOURCE / "samples.css").read_text("utf-8"),
        lang=lang, fiction=fiction, domain=domain)
    doc = HTML(string=html, base_url=root.resolve().as_uri() + "/").render()
    if len(doc.pages) != len(case["pages"]):
        raise ValueError(f"{lang} {case['ref']}: review pagination")
    for i, page in enumerate(doc.pages, 1):
        gap = page.anchors[f"footer-{i}"][1] - page.anchors[f"end-{i}"][1]
        print(lang, case["ref"], i, "footer clearance", round(gap * 25.4 / 96, 1), "mm")
        if gap < 12:
            raise ValueError(f"{lang} {case['ref']}: content too close to footer on page {i}")
    return doc.write_pdf(pdf_tags=True)


def build_samples(root, env, lang, domains, t, save, worksheets, cases):
    domain = domains[lang]
    assets = root / "assets"
    fiction = t("Ejemplo ficticio", "Fikziozko adibidea")
    extra = json.loads((SOURCE / f"annex-{lang}.json").read_text("utf-8"))
    downloads = {}
    for key, case in cases.items():
        code = {"response": "RD", "report": "OT", "example": "SW"}[key]
        prefix = f"MKDL-{code}-{lang.upper()}"
        files = {}
        links = {"description": case["description"]}

        def emit(label, name, content, folder=""):
            save("assets/" + name, content)
            links[label] = "/assets/" + name
            files[folder + name] = content

        pdf_name = prefix + ".pdf"
        if key in ("response", "report"):
            # Keep the workshop's decision separate from the request sent to the maintainer.
            decision = "MKDL-DEC-" + lang.upper()
            internal = t("03-Uso-interno/", "03-Barne-erabilera/")
            for label, ext, blob in zip(("decision", "decision_text"), ("docx", "txt"),
                                        worksheets["decision"], strict=True):
                name = f"{decision}.{ext}"
                if key == "response":
                    save("assets/" + name, blob)
                links[label] = "/assets/" + name
                files[internal + name] = blob
        if key == "response":
            pdf_name = t("ejemplo-informe-respaldo.pdf", "adibidea-barne-txostena.pdf")
            evidence = t("ejemplo-registro-copias.csv", "adibidea-kopien-erregistroa.csv")
            stem = t("ejemplo-respuesta-editable", "adibidea-erantzuna")
            word, plain = letter(case, lang, fiction, evidence, assets)
            folder = t("02-Borrador/", "02-Zirriborroa/")
            emit("word", stem + ".docx", word, folder)
            emit("text", stem + ".txt", plain, folder)
            links["questions"] = case["letter"]["questions"]
            emit("questionnaire", prefix + "-AC-001.csv", table(extra["questionnaire"]), internal)
            columns = extra["questionnaire"][0].copy()
            columns[2] = t("Comprobación del taller", "Lantegiaren egiaztapena")
            columns.append(t("Referencia del comprador", "Eroslearen erreferentzia"))
            checks = [row + ["CONT-01"] for row in extra["continuity"]]
            emit("continuity", prefix + "-CO-001.csv", table([columns, *checks]), internal)
            card = f"MKDL-HOM-{lang.upper()}.pdf"
            files[t("00-Proveedor/", "00-Hornitzailea/") + card] = (assets / card).read_bytes()
            for ext, blob in zip(("docx", "txt"), worksheets["plan"], strict=True):
                emit("plan_" + ext, f"{prefix}-PLAN.{ext}", blob, internal)
            sheet = worksheets["sheet"]
            emit("sheet", prefix + "-AC.docx", sheet[0], internal)
            emit("sheet_text", prefix + "-AC.txt", sheet[1], internal)
            trial_name = f"MKDL-A04-{lang.upper()}.txt"
            files["A04/" + trial_name] = worksheets["trial"][1]
            links["trial_text"] = "/assets/" + trial_name
            emit("csv", evidence, table([case["letter"]["columns"]] + [
                [f"2026-11-{n:02}", "FICHEROS-01", "Copia_documentos", "Correcto", fiction.upper()]
                for n in range(2, 7)]), folder)
        else:
            emit("csv", prefix + ".csv", register(case, t, fiction, domain))
        emit("pdf", pdf_name, report(root, env, lang, domain, fiction, case))
        if key == "report":
            for code in ("a01", "a02"):
                for ext, blob in zip(("docx", "txt"), worksheets[code], strict=True):
                    emit(code + "_" + ext, f"MKDL-{code.upper()}-{lang.upper()}.{ext}", blob,
                         t("Pliegos/", "Baldintza-agiriak/"))
            trial = worksheets["trial"]
            stem = "MKDL-A04-" + lang.upper()
            emit("trial_word", stem + ".docx", trial[0], "A04/")
            emit("trial_text", stem + ".txt", trial[1], "A04/")
            attachments = {}
            if lang == "eu":
                for code in ("A01", "A04"):
                    attachments[f"MKDL-{code}-EU.pdf"] = report(root, env, lang, domain, fiction, extra[code])
                for source, name in (("supplier-eu.csv", "MKDL-A01-EU.csv"),
                                     ("tracking-eu.csv", "MKDL-Jarraipena-EU.csv")):
                    with (SOURCE / source).open(encoding="utf-8-sig", newline="") as src:
                        attachments[name] = table(list(csv.reader(src, delimiter=";")))
                attachments["MKDL-A01-EU.zip"] = archive({
                    name: attachments[name] for name in ("MKDL-A01-EU.pdf", "MKDL-A01-EU.csv")
                })
                links["full_html"] = complete_report(root, env, attachments, archive, table, worksheets)
                names = ALIASES
            else:
                originals = SOURCE.parents[1] / "assets"
                attachments = {name: (originals / name).read_bytes() for name in OT_FILES}
                names = {}
            for name, blob in attachments.items():
                save("assets/" + name, blob)
            for original in OT_ANNEXES:
                name = names.get(original, original)
                folder = t("Anexos-ES/", "Eranskinak-EU/")
                if original in ("MKDL_Pliego_A01.pdf", "MKDL_Catalogo_Proveedor.csv"):
                    folder += "A01/"
                if original == "MKDL_Revision_Trimestral.csv":
                    folder += t("Seguimiento/", "Jarraipena/")
                    blank = t("MKDL-Seguimiento-ES.csv", "MKDL-Jarraipen-orria-EU.csv")
                    for label, sheet in (("tracking_sheet", blank), ("industrial", f"MKDL-A01-10S-{lang.upper()}.csv")):
                        links[label] = "/assets/" + sheet
                        files[folder + sheet] = attachments[sheet]
                files[folder + name] = attachments[name]
            for label, original in (("trial", "MKDL_Pliego_A04.pdf"), ("supplier", "MKDL_Encargo_A01.zip"),
                                    ("tracking", "MKDL_Revision_Trimestral.csv")):
                links[label] = "/assets/" + names.get(original, original)
        if key == "example":
            folder = t("03-Dos-modulos/", "03-Bi-modulu/")
            emit("coverage_csv", prefix + "-002.csv", coverage_register(extra, t, fiction), folder)
            emit("security", prefix + "-003.pdf", report(root, env, lang, domain, fiction, extra["security"]),
                 t("05-Pruebas/", "05-Probak/"))
            buyer = {**extra["buyer"], "ref": extra["coverage"]["ref"], "date": extra["coverage_follow"]["date"]}
            emit("buyer", prefix + "-002-EXT.pdf", report(root, env, lang, domain, fiction, buyer),
                 t("04-Comprador/", "04-Eroslea/"))
            for label, suffix in (("executive", "DIR"), ("technical", "TEC")):
                delivery = {**extra[label], "ref": extra["coverage"]["ref"], "date": extra["coverage"]["date"]}
                emit(label, f"{prefix}-002-{suffix}.pdf", report(root, env, lang, domain, fiction, delivery), folder)
            for label, suffix in (("coverage", "-002.pdf"), ("coverage_follow", "-002-V1.pdf")):
                emit(label, prefix + suffix, report(root, env, lang, domain, fiction, extra[label]), folder)
            emit("follow", prefix + "-V1.pdf", report(root, env, lang, domain, fiction, case["follow"]),
                 t("02-Verificacion-opcional/", "02-Aukerako-egiaztapena/"))
        resources = [domain]
        if key == "response":
            documents = commercial_files(t)
            for stem in documents.values():
                filename = stem + ".docx"
                files[internal + filename] = (assets / filename).read_bytes()
            other = t("eu", "es")
            links["other_zip"] = f"{domains[other]}/assets/MKDL-RD-{other.upper()}.zip"
            resources = [
                t("Presupuesto y contrato del ejemplo", "Adibideko aurrekontua eta kontratua"),
                domain + "/muestra-respuesta.html#ejemplo-contratacion",
                t("Presupuesto", "Aurrekontua") + f" (DOCX)  {domain}/assets/{documents['quote']}.docx",
                t("Contrato", "Kontratua") + f" (DOCX)  {domain}/assets/{documents['contract']}.docx",
                t("Paquete en euskera", "Paketea gaztelaniaz") + " (ZIP)  " + links["other_zip"],
            ]
        guide = [f"MKDL · {case['service']} · {case['ref']}", fiction, "", case["guide"],
                 "", *sorted(files), "", *resources, ""]
        files[t("LEEME.txt", "IRAKURRI.txt")] = "\n".join(guide).encode()
        name = prefix + ".zip"
        save("assets/" + name, archive(files))
        links["zip"] = "/assets/" + name
        downloads[key] = links
    return downloads
