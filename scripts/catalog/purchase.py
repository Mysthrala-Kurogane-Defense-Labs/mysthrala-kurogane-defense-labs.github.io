"""Fictional quotes, contracts and editable workshop templates."""
import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from resvg_py import svg_to_bytes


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


def add_field(paragraph, label, prompt, number, prefix):
    """Keep the prompt readable as text even in readers without Word controls."""
    paragraph.add_run(label + "  ").bold = True
    control = OxmlElement("w:sdt")
    props = OxmlElement("w:sdtPr")
    for key, value in (("alias", label), ("tag", f"{prefix}-{number:02}"), ("id", str(number))):
        element = OxmlElement("w:" + key)
        element.set(qn("w:val"), value)
        props.append(element)
    props.append(OxmlElement("w:text"))
    control.append(props)
    content = OxmlElement("w:sdtContent")
    content.append(paragraph.add_run(f"[{prompt}]")._r)
    control.append(content)
    paragraph._p.append(control)


def document(pages, terms, lang, logo, reference="EJ-RD-001"):
    doc = Document()
    meta = doc.core_properties
    meta.title = pages[0][0][1]
    meta.subject = terms["stamp"]
    meta.author = meta.last_modified_by = "MKDL"
    meta.comments = ""
    meta.language = lang
    meta.created = meta.modified = datetime(2026, 11, 10)
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(19)
    section.top_margin, section.bottom_margin = Mm(26), Mm(20)
    section.header_distance = section.footer_distance = Mm(10)
    doc.styles.element.find(".//" + qn("w:lang")).set(qn("w:val"), lang + "-ES")
    for name, size, color in (("Normal", 11, "191A2D"), ("Title", 22, "191A2D"),
                              ("Subtitle", 12, "47445B"), ("Heading 1", 14, "5030A4")):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.line_spacing = 1.06
        style.paragraph_format.space_before = Pt(6 if name == "Heading 1" else 0)
        style.paragraph_format.space_after = Pt(5)
    head = section.header.paragraphs[0]
    head.add_run().add_picture(BytesIO(logo), width=Mm(38))._inline.docPr.set("descr", "MKDL")
    stamp = head.add_run("       " + terms["stamp"])
    stamp.font.size, stamp.font.color.rgb = Pt(9.5), RGBColor.from_string("5030A4")
    stamp.bold = True
    foot = section.footer.paragraphs[0]
    foot.add_run(f"MKDL    /    {reference}     ·     " + terms["page"] + "   ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    foot._p.append(field)
    field_number = 0
    for number, page in enumerate(pages):
        for index, (kind, content) in enumerate(page):
            if kind == "field":
                field_number += 1
                prefix = "RD" if reference == "EJ-RD-001" else reference.split("-")[-1]
                add_field(doc.add_paragraph(), *content, field_number, prefix)
                continue
            if kind != "table":
                p = doc.add_paragraph(content, style=kind)
                p.paragraph_format.page_break_before = bool(number and not index)
                continue
            table = doc.add_table(rows=0, cols=2)
            table.style = "Light Shading Accent 1"
            table.columns[0].width, table.columns[1].width = Mm(123), Mm(49)
            for i, row in enumerate(content):
                cells = table.add_row().cells
                if not i:
                    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                for j, item in enumerate(row):
                    cells[j].text = item
                    cells[j].paragraphs[0].runs[0].bold = i in (0, len(content) - 1)
    buf = BytesIO()
    doc.save(buf)
    with ZipFile(buf) as src:
        return archive({name: src.read(name) for name in src.namelist()})


def materials(root, lang):
    terms = json.loads(Path(__file__).with_name(f"purchase-{lang}.json").read_text("utf-8"))
    logo = svg_to_bytes(svg_string=(root / "assets/mkdl-logo.svg").read_text("utf-8"), width=900)
    return terms, logo


def commercial_files(t):
    return {"quote": t("ejemplo-presupuesto", "adibidea-aurrekontua"),
            "contract": t("ejemplo-contrato-servicios", "adibidea-kontratua")}


def build_terms(root, lang, t, save):
    terms, logo = materials(root, lang)
    # EJ-RD-001 records a fictional November quote, independent of today's tariffs.
    amounts = ["1.950,00 €", "409,50 €", "2.359,50 €"]
    tables = [v for page in terms["quote"] for k, v in page if k == "table"]
    if len(tables) != 1 or [row[1] for row in tables[0][1:]] != amounts:
        raise ValueError(f"{lang}: invalid EJ-RD-001 base, VAT or total")
    contract = " ".join(v for page in terms["contract"] for _, v in page)
    if not all(amount in contract for amount in (amounts[0], amounts[2], t("21 %", "% 21"))):
        raise ValueError(f"{lang}: check EJ-RD-001 contract against its quote")
    for key, name in commercial_files(t).items():
        save(f"assets/{name}.docx", document(terms[key], terms, lang, logo))
    return {key: worksheet(terms, key, lang, logo) for key in ("sheet", "trial", "decision", "plan", "a01", "a02")}


def worksheet(terms, key, lang, logo):
    sheet = terms[key]
    rows = sheet["rows"]
    ref = {"sheet": "RD-AC", "trial": "A04", "decision": "MKDL-DEC", "plan": "RD-PLAN", "a01": "A01", "a02": "A02"}[key]
    word = document([rows], {**sheet, "page": terms["page"]}, lang, logo, ref)
    plain = [sheet["stamp"], ""]
    for kind, value in rows:
        plain.append(f"{value[0]}  [{value[1]}]" if kind == "field" else value)
    return word, ("\n".join(plain) + "\n").encode()
