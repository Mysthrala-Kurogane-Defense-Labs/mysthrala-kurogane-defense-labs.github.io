"""Author the three synthetic deliveries and their public downloads."""
import csv
import hashlib
import json
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from resvg_py import svg_to_bytes
from weasyprint import HTML

SOURCE = Path(__file__).parent
INPUTS = {"annex-es.json", "annex-eu.json", "supplier-eu.csv", "tracking-eu.csv",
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
OT_SHARED = (*OT_ANNEXES, "muestra-decision.png", "muestra-decision-384.webp", "muestra-decision-1072.webp", "MKDL_Decisiones_y_Plan.pdf", "MKDL_Muestra_Sintetica.zip",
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


def archive(files):
    """Fixed ZIP metadata for the kits and OOXML, independent of the build clock."""
    stream = BytesIO()
    with ZipFile(stream, "w") as out:
        for name, blob in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            out.writestr(info, blob, compress_type=ZIP_DEFLATED)
    return stream.getvalue()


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
                            "Baldintza guztiak · Matrizea gaztelaniaz"))
        columns.insert(7, t("Ruta de la matriz en el ZIP", "Matrizearen bidea ZIP fitxategian"))
    rows = [columns]
    for i, (action, evidence, status) in enumerate(zip(
            case["actions"], case["evidence"], case["pending"], strict=True)):
        row = [fiction + " · " + case["ref"], *action, evidence, status, "", "", "", ""]
        if software:
            row[2:2] = [case["summary"][i], case["priority"][i]]
        else:
            row.insert(6, domain + "/assets/MKDL_Matriz_Sintetica.csv")
            row.insert(7, "Anexos-ES/MKDL_Matriz_Sintetica.csv")
            if action[0].split()[0] == "A02":
                row[3] = case["immediate"] + " " + row[3]
        rows.append(row)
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
    for i, text in enumerate(data["body"]):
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


def build_samples(root, env, lang, domain, t, save, generated, cases):
    assets = root / "assets"
    # The long Spanish report and the original, publicly linked downloads
    # must come from the same revision even when the EU checkout is older.
    originals = SOURCE.parents[1] / "assets"
    for name in OT_SHARED:
        if (assets / name).resolve() == originals / name:
            generated.add("assets/" + name)
        else:
            save("assets/" + name, (originals / name).read_bytes())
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
        if key == "response":
            pdf_name = t("ejemplo-informe-respaldo.pdf", "adibidea-barne-txostena.pdf")
            evidence = t("ejemplo-registro-copias.csv", "adibidea-kopien-erregistroa.csv")
            stem = t("ejemplo-respuesta-editable", "adibidea-erantzuna")
            word, plain = letter(case, lang, fiction, evidence, assets)
            folder = t("02-Borrador/", "02-Zirriborroa/")
            emit("word", stem + ".docx", word, folder)
            emit("text", stem + ".txt", plain, folder)
            emit("csv", evidence, table([case["letter"]["columns"]] + [
                [f"2026-11-{n:02}", "FICHEROS-01", "Copia_documentos", "Correcto", fiction.upper()]
                for n in range(2, 7)]), folder)
        else:
            emit("csv", prefix + ".csv", register(case, t, fiction, domain))
        emit("pdf", pdf_name, report(root, env, lang, domain, fiction, case))
        if key == "report":
            for name in OT_ANNEXES:
                folder = "Anexos-ES/"
                if name in ("MKDL_Pliego_A01.pdf", "MKDL_Catalogo_Proveedor.csv"):
                    folder += "A01/"
                if name == "MKDL_Revision_Trimestral.csv":
                    folder += "Seguimiento/"
                files[folder + name] = (assets / name).read_bytes()
            links.update(trial="/assets/MKDL_Pliego_A04.pdf", supplier="/assets/MKDL_Encargo_A01.zip",
                         tracking="/assets/MKDL_Revision_Trimestral.csv")
            if lang == "eu":
                def localized_csv(name):
                    source = (SOURCE / name).read_text("utf-8")
                    return table(list(csv.reader(StringIO(source), delimiter=";")))

                folder = "Eranskinak-EU/"
                brief = report(root, env, lang, domain, fiction, extra["A01"])
                catalog = localized_csv("supplier-eu.csv")
                pair = {"MKDL-A01-EU.pdf": brief, "MKDL-A01-EU.csv": catalog}
                for name, blob in pair.items():
                    save("assets/" + name, blob)
                    files[folder + "A01/" + name] = blob
                save("assets/MKDL-A01-EU.zip", archive(pair))
                links["supplier"] = "/assets/MKDL-A01-EU.zip"
                emit("trial", "MKDL-A04-EU.pdf", report(root, env, lang, domain, fiction, extra["A04"]), folder)
                emit("tracking", "MKDL-Jarraipena-EU.csv", localized_csv("tracking-eu.csv"), folder)
        if key == "example":
            emit("coverage", prefix + "-002.pdf", report(root, env, lang, domain, fiction, extra["coverage"]),
                 t("03-Dos-modulos/", "03-Bi-modulu/"))
            emit("follow", prefix + "-V1.pdf", report(root, env, lang, domain, fiction, case["follow"]),
                 t("02-Verificacion-opcional/", "02-Aukerako-egiaztapena/"))
        guide = [f"MKDL · {case['service']} · {case['ref']}", fiction, "", case["guide"],
                 "", *sorted(files), "", domain, ""]
        files[t("LEEME.txt", "IRAKURRI.txt")] = "\n".join(guide).encode()
        name = prefix + ".zip"
        save("assets/" + name, archive(files))
        links["zip"] = "/assets/" + name
        downloads[key] = links
    return downloads
