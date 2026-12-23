"""Verify reciprocal navigation and shared pricing after packaging both checkouts."""
from collections import Counter
import csv
from datetime import datetime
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


def check_sheet(assets, base, prefix, count):
    """Word controls must be editable, labelled and backed by the plain-text sheet."""
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with ZipFile(assets / f"{base}.docx") as word:
        body = ElementTree.fromstring(word.read("word/document.xml"))
    controls = body.findall(f".//{namespace}sdt")
    check(len(controls) == count, f"{base}: incomplete worksheet")
    text = (assets / f"{base}.txt").read_text(encoding="utf-8").splitlines()
    for i, control in enumerate(controls, 1):
        props = control.find(namespace + "sdtPr")
        name = f"{prefix}-{i:02}"
        check(props is not None and props.find(namespace + "text") is not None
              and props.find(namespace + "lock") is None, f"{base}: not an editable field {name}")
        tag = props.find(namespace + "tag")
        label = props.find(namespace + "alias")
        check(tag is not None and tag.get(namespace + "val") == name, f"{base}: wrong field {name}")
        prompt = "".join(control.itertext())
        check(label is not None and prompt and f'{label.get(namespace + "val")}  {prompt}' in text,
              f"{base}: check the plain-text equivalent of {name}")


def check_draft(assets, lang):
    stem, subject = (("ejemplo-respuesta-editable", "Asunto  Respuesta a la solicitud [referencia]")
                     if lang == "ES" else ("adibidea-erantzuna", "Gaia  [Erreferentzia] eskaerari erantzuna"))
    with ZipFile(assets / f"{stem}.docx") as word:
        body = ElementTree.fromstring(word.read("word/document.xml"))
        paragraphs = ["".join(p.itertext()) for p in body.findall(".//{*}p")]
    for lines in (paragraphs, (assets / f"{stem}.txt").read_text(encoding="utf-8").splitlines()):
        check([line for line in lines if line.startswith(subject.split()[0])] == [subject],
              f"{stem}: use a neutral subject in both copies")
        before = lines[:lines.index(subject)]
        after = lines[lines.index(subject) + 1:]
        if lang == "EU":
            check(any("Zer datu berreskuratu behar ditugu" in line for line in after),
                  f"{stem}: the workshop is responsible for recovery")
        for item in ("FICHEROS-01", "Copia_documentos"):
            check(item not in " ".join(before) and item in " ".join(after), f"{stem}: keep {item} in the body")


def check_coverage(path, lang):
    title, rows = csv_rows(path)
    dates = ("09/12/2026", "14/12/2026") if lang == "ES" else ("2026/12/09", "2026/12/14")
    decision = (["Cotejo interno", "Evidencia aportada por", "Verificado por", "Firma de la adenda",
                 "Decisión de envío", "Responsable del envío", "Fecha de decisión"] if lang == "ES"
                else ["Barne-alderaketa", "Froga aurkeztu duena", "Egiaztatu duena", "Eranskinaren sinatzailea",
                      "Bidaltzeko erabakia", "Bidalketaren arduraduna", "Erabakiaren data"])
    correction = (["Responsable de corrección", "Fecha objetivo"] if lang == "ES"
                  else ["Zuzenketaren arduraduna", "Helburu-data"])
    check(len(title) == 20 and title[11:] == decision[:4] + correction + decision[4:],
          f"{path}: separate verification, correction and release decisions")
    check([r[1] for r in rows] == ["C-01", "C-02"], f"{path}: unexpected control IDs")
    check(rows[0][15:17] == ["No procede" if lang == "ES" else "Ez dagokio"] * 2 and
          rows[1][15:17] == (["Producto", "11/12/2026"] if lang == "ES" else ["Produktu-taldea", "2026/12/11"]),
          f"{path}: assign only the correction of C-02")
    for row, evidence in zip(rows, ("L-17", "X-17"), strict=True):
        check(row[11].startswith("Calidad" if lang == "ES" else "Kalitate-taldea")
              and row[12] == ("Producto" if lang == "ES" else "Produktu-taldea")
              and all("MKDL" in item for item in row[13:15]), f"{path}: check roles for {row[1]}")
        check(row[0].endswith(" · EJ-SW-002") and (row[3], row[7]) == dates
              and row[4].startswith(evidence + " · ") and row[8].startswith(evidence + "-V1 · ")
              and "3.2.1" in row[8] and "R4" in row[9] and all(row[:-3]) and not any(row[-3:]),
              f"{path}: incorrect evidence, date or approval for {row[1]}")
    check("X-17-V1" in rows[1][10] and "X-17 " in rows[1][10], f"{path}: distinguish the two exports")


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
            annex = "Eranskinak-EU/" if lang == "EU" else "Anexos-ES/"
            primary = []
            for name in names:
                if name == guide:
                    continue
                file = Path(name).name
                check(name in index and kit.read(name) == (assets / file).read_bytes(),
                      f"{base}: missing or outdated {name}")
                if name.startswith(annex):
                    check(service == "OT", f"Unexpected attachment {name}")
                    if lang == "EU" and "/A01/" not in name:
                        check(any(urlsplit(link).path.lstrip("/") == "assets/" + file for link in page.links),
                              f"Missing translated attachment {file}")
                else:
                    check(f"/assets/{file}" in page.links, f"{base}: missing direct link to {file}")
                    primary.append(file)
            expected = {"RD": [".pdf"] * 2 + [".docx"] * 6 + [".txt"] * 5 + [".csv"] * 3,
                        "OT": [".pdf", ".csv"] + [".docx", ".txt"] * 4,
                        "SW": [".pdf"] * 8 + [".csv"] * 2}[service]
            check(Counter(Path(f).suffix for f in primary) == Counter(expected), base)
            internal = "03-Uso-interno/" if lang == "ES" else "03-Barne-erabilera/"
            if service in ("RD", "OT"):
                decision = f"MKDL-DEC-{lang}"
                check(all(internal + decision + ext in names for ext in (".docx", ".txt")),
                      f"{base}: keep the decision sheet internal")
                check_sheet(assets, decision, "DEC", 10)
                response = "Respuesta del comprador" if lang == "ES" else "Eroslearen erantzuna"
                check(response in (assets / (decision + ".txt")).read_text("utf-8"),
                      f"{base}: record the buyer's response to the specific test report")
            if service == "SW":
                joint = ("-002.pdf", "-002-V1.pdf", "-002.csv", "-002-DIR.pdf", "-002-TEC.pdf")
                check(set(primary) == {base + suffix for suffix in (".pdf", ".csv", "-V1.pdf", "-002-EXT.pdf", "-003.pdf", *joint)}, base)
                external = "04-Comprador/" if lang == "ES" else "04-Eroslea/"
                check([n for n in names if n.startswith(external)] == [external + base + "-002-EXT.pdf"],
                      f"{base}: keep the external report apart from internal files")
                joint_folder = "03-Dos-modulos/" if lang == "ES" else "03-Bi-modulu/"
                check(all(joint_folder + base + suffix in names for suffix in joint),
                      f"{base}: keep EJ-SW-002 and its verification together")
                security = "05-Pruebas/" if lang == "ES" else "05-Probak/"
                check(security + base + "-003.pdf" in names, f"{base}: separate the security test example")
                check_coverage(assets / (base + "-002.csv"), lang)
            if service == "RD":
                provider = "00-Proveedor/" if lang == "ES" else "00-Hornitzailea/"
                check(provider + f"MKDL-HOM-{lang}.pdf" in names, f"{base}: separate the real supplier details")
                plan = base + "-PLAN"
                check(all(internal + plan + ext in names for ext in (".docx", ".txt")),
                      f"{base}: keep the planning sheet internal")
                check_sheet(assets, plan, "PLAN", 10)
                continuity = base + "-CO-001.csv"
                header, questions = csv_rows(assets / continuity)
                check(internal + continuity in names and len(header) == 9
                      and header[-1] == ("Referencia del comprador" if lang == "ES" else "Eroslearen erreferentzia")
                      and all(len(r) == len(header) and r[-1] == "CONT-01" for r in questions)
                      and header[2] == ("Comprobación del taller" if lang == "ES" else "Lantegiaren egiaztapena")
                      and [r[1] for r in questions] == ["P-01", "P-02", "P-03"]
                      and all("EJ-RD-001" in r[0] and all(r) for r in questions)
                      and all(s in questions[0][3] for s in ("FICHEROS-01", "Copia_documentos", "Correcto"))
                      and [r[5] for r in questions] == (["Documentado", "Pendiente de comprobación", "Sin acreditar"]
                          if lang == "ES" else ["Dokumentatuta", "Egiaztatzeke", "Frogatzeke"]),
                      f"{base}: separate recorded copies from recovery and duration")
                other = ("https://mkdl.eus/assets/MKDL-RD-EU.zip" if lang == "ES"
                         else "https://mkdl.jp/assets/MKDL-RD-ES.zip")
                check(other in page.links and any(line.endswith(other) for line in index),
                      f"{base}: missing alternative language download")
                check(all(internal + base + suffix in names for suffix in ("-AC.docx", "-AC.txt", "-AC-001.csv")),
                      f"{base}: separate the internal worksheet from the buyer draft")
                grid = (assets / f"{base}-AC-001.csv").read_text(encoding="utf-8-sig")
                header, permissions, withdrawal = csv.reader(StringIO(grid), delimiter=";")
                check(len(set(header)) == 8 and all(len(row) == 8 and all(row) for row in (header, permissions, withdrawal))
                      and all("EJ-AC-001" in row[0] for row in (permissions, withdrawal))
                      and permissions[1] == "P-01" and withdrawal[1] == "P-02"
                      and permissions[4] != withdrawal[4] and permissions[5] != withdrawal[5]
                      and "3" in withdrawal[3] and "5" in withdrawal[3],
                      f"{base}: preserve responsibility and conflicting dates in the access questionnaire")
                check("autorizacion" in page.ids, f"{base}: worksheet anchor")
                check_sheet(assets, base + "-AC", "AC", 18)
                terms = ("Huellas PGP", "Prueba de correo cifrado") if lang == "ES" else (
                    "PGP hatz-markak", "Posta zifratuaren proba")
                fields = (assets / f"{base}-AC.txt").read_text("utf-8").splitlines()
                original = "Consulta del original" if lang == "ES" else "Jatorrizkoa ikusteko baimena"
                section = next((i for i, line in enumerate(fields) if line.startswith("2. ")), 0)
                check(any(line.startswith(original + "  [") for line in fields[:section]),
                      f"{base}: decide on access to originals before authorising an extract")
                owner = "Seguimiento del borrado" if lang == "ES" else "Ezabaketaren jarraipena"
                check(any(line.startswith(owner + "  [") for line in fields[:section]),
                      f"{base}: assign responsibility for obtaining confirmation at signature")
                check(all(any(line.startswith(term + "  [") for line in fields) for term in terms),
                      f"{base}: missing checks for PGP fingerprints or encrypted email")
                check_draft(assets, lang)
                docs = ("ejemplo-presupuesto", "ejemplo-contrato-servicios") if lang == "ES" else (
                    "adibidea-aurrekontua", "adibidea-kontratua")
                check(all(f"/assets/{f}.docx" in page.links for f in docs), f"{base}: contracting samples")
                check(all(internal + f + ".docx" in names for f in docs),
                      f"{base}: keep offline quote and contract in the internal folder")
                check("/muestra-ot-check.html#a04" in page.links, f"{base}: missing route to the editable A04")
                check(f"A04/MKDL-A04-{lang}.txt" in names and
                      any("A04" in line and ("mantenedor" if lang == "ES" else "mantentzaile") in line
                          for line in index), f"{base}: separate the maintenance request and explain it offline")
                check("/detalle-servicio.html#ejemplo-accesos" in page.links
                      and "ejemplo-accesos" in pages[f"https://{domain}/detalle-servicio.html"].ids,
                      f"{base}: missing direct route to the access example")
                check(f"https://{domain}/muestra-respuesta.html#ejemplo-contratacion" in index and
                      all(any(line.endswith(f"https://{domain}/assets/{f}.docx") for line in index) for f in docs),
                      f"{base}: link to the quote and contract from the package guide")
                dates = (("26/11/2026", "17/12/2026", "18/12/2026", "21/12/2026") if lang == "ES"
                         else ("2026/11/26", "2026/12/17", "2026/12/18", "2026/12/21"))
                with ZipFile(assets / (docs[0] + ".docx")) as quote:
                    document = ElementTree.fromstring(quote.read("word/document.xml"))
                    paragraphs = document.findall(".//{*}p")
                    controls = document.findall(".//{*}sdt")
                    labels = (["Total de MKDL sin IVA", "Coste externo sin IVA", "Fecha límite de aprobación interna"]
                              if lang == "ES" else
                              ["MKDLren guztizkoa BEZik gabe", "Kanpoko kostua BEZik gabe", "Barne-onarpenerako azken eguna"])
                    for control, label in zip(controls, labels, strict=True):
                        props = control.find("{*}sdtPr")
                        alias = props.find("{*}alias")
                        check(props.find("{*}text") is not None and props.find("{*}lock") is None
                              and alias is not None and label in alias.attrib.values(), f"{base}: check {label}")
                    schedule = ["".join(p.itertext()) for p in paragraphs]
                    approval = (("La firma del presupuesto no autoriza la salida", "apartado 2") if lang == "ES"
                                else ("ez du erregistro-zatia lantegitik ateratzeko baimenik ematen", "2. atalean"))
                    check(any(all(term in p for term in approval) for p in schedule),
                          f"{base}: separate the quote from the extract decision")
                    incidents = (("envío indebido", "pérdida del extracto", "sospecha de acceso no autorizado",
                                  "avisar sin demora") if lang == "ES" else
                                 ("oker bidali", "galdu", "baimenik gabe", "susmatuz gero", "jakinarazi berehala"))
                    check(any(all(term in p for term in incidents) for p in schedule),
                          f"{base}: missing incident notification conditions")
                    check(all(any(p.startswith(date) for p in schedule) for date in dates[:3])
                          and any(dates[3] in p for p in schedule), f"{base}: check the sample deadlines")
            register, = (f for f in primary if f.endswith(".csv") and not f.endswith(("-002.csv", "-AC-001.csv", "-CO-001.csv")))
            content = (assets / register).read_text(encoding="utf-8-sig")
            rows = list(csv.reader(StringIO(content), delimiter=";"))
            check(len(rows) == count + 1 and all(len(r) == len(rows[0]) for r in rows), register)
            check(len(set(rows[0])) == len(rows[0]) and all(rows[0]), f"{register}: invalid headers")
            if service == "OT":
                forms = "Pliegos/" if lang == "ES" else "Baldintza-agiriak/"
                for code in ("A01", "A02"):
                    stem = f"MKDL-{code}-{lang}"
                    check(all(forms + stem + ext in names for ext in (".txt", ".docx")),
                          f"{base}: missing editable {code}")
                    check_sheet(assets, stem, code, 10)
                trial = f"MKDL-A04-{lang}"
                check(all(f"A04/{trial}.{ext}" in names for ext in ("docx", "txt")), f"{base}: missing A04")
                check_sheet(assets, trial, "A04", 13)
                limit = "Límite del taller sin IVA (opcional)" if lang == "ES" else "Lantegiaren muga, BEZik gabe (aukerakoa)"
                request = (assets / f"{trial}.txt").read_text("utf-8")
                check(limit in request, f"{base}: A04 cost ceiling")
                milestones = (("fecha de entrega del plan", "fecha de prueba", "fecha de entrega del acta firmada")
                              if lang == "ES" else ("plana entregatzeko data", "probaren data", "akta sinatua entregatzeko data"))
                check(all(s in request for s in milestones)
                      and ("dos fechas" if lang == "ES" else "bi data") not in request.lower(),
                      f"{base}: distinguish the dates of the plan, test and signed report")
                check(rows[0][4] == ("Comprobaciones" if lang == "ES" else "Egiaztapenak"), register)
                check(all(row[6] == f"https://{domain}/assets/MKDL_Matriz_Sintetica.csv"
                          for row in rows[1:]), f"{register}: missing full matrix reference")
                check(all(row[7] == annex + "MKDL_Matriz_Sintetica.csv" and row[7] in names
                          for row in rows[1:]), f"{register}: missing offline matrix")
                annexes = {n.removeprefix(annex) for n in names if n.startswith(annex)}
                common = {
                    "MKDL_Ejemplo_Informe_Gerencia.pdf", "MKDL_Matriz_Sintetica.csv",
                    "MKDL_Inventario_Sintetico.csv", "MKDL_Comprobaciones_Sinteticas.csv",
                    "MKDL_Evidencias_Sinteticas.csv", "MKDL_Catalogo_Recuperacion.csv",
                    "MKDL_Encargos_Proveedor.csv", "MKDL_Pliego_A02.pdf",
                }
                check("/assets/MKDL_Pliego_A02.pdf" in page.links, f"Missing A02 in {base}")
                _, evidence = csv_rows(assets / "MKDL_Evidencias_Sinteticas.csv")
                _, requests = csv_rows(assets / "MKDL_Encargos_Proveedor.csv")
                source, = (r for r in evidence if r[0] == "E11")
                brief, = (r for r in requests if r[1] == "A02")
                empty, caveat = (("Sin valor en la exportación", "No documenta la fecha de caducidad")
                                 if lang == "ES" else
                                 ("Esportazioan baliorik gabe", "Iraungitze-data ez dago esportazioan dokumentatuta"))
                check(empty in source[6] and caveat in brief[5],
                      f"{base}: missing expiry data in E11 cannot establish that the account never expires")
                if lang == "EU":
                    pair = "MKDL-A01-EU.zip"
                    members = {"MKDL-A01-EU.pdf", "MKDL-A01-EU.csv"}
                    template = "Jarraipena/MKDL-Jarraipen-orria-EU.csv"
                    others = {"MKDL-A04-EU.pdf", "Jarraipena/MKDL-Jarraipena-EU.csv"}
                else:
                    pair = "MKDL_Encargo_A01.zip"
                    members = {"MKDL_Pliego_A01.pdf", "MKDL_Catalogo_Proveedor.csv"}
                    template = "Seguimiento/MKDL-Seguimiento-ES.csv"
                    others = {"MKDL_Pliego_A04.pdf", "Seguimiento/MKDL_Revision_Trimestral.csv"}
                example = f"MKDL-A01-10S-{lang}.csv"
                example_path = Path(template).with_name(example).as_posix()
                check(annexes == common | others | {template, example_path} | {"A01/" + m for m in members},
                      f"{base}: check the full report, provider briefs and tables")
                blank = Path(template).name
                title, entries = csv_rows(assets / blank)
                check("/assets/" + blank in page.links and len(title) == 14 and len(entries) == count
                      and all(not any(row) for row in entries), f"{base}: expected one empty row per action")
                check(title[1:3] == (["Proceso", "Proveedor"] if lang == "ES" else ["Prozesua", "Hornitzailea"]),
                      f"{base}: distinguish the process and supplier for each action")
                evidence = (["Evidencia exigida para cerrar", "Evidencia recibida"] if lang == "ES" else
                            ["Ixteko eskatutako froga", "Jasotako froga"])
                identifiers = ["Activo", "ID de objeto"] if lang == "ES" else ["Aktiboa", "Objektuaren IDa"]
                check(title[11:13] == identifiers, f"{base}: distinguish each asset and object")
                check(title[5:7] == evidence, f"{base}: separate required and received evidence")
                rule = ("una fila por acción, proceso y proveedor" if lang == "ES" else
                        "errenkada bana ekintza, prozesu eta hornitzaile konbinazio bakoitzeko")
                check(any(rule in line.lower() for line in index), f"{base}: explain how to track partial deliveries")
                headers, partial = csv_rows(assets / example)
                check("/assets/" + example in page.links and headers == title and len(partial) == 2,
                      f"{base}: missing two-supplier example")
                closed, pending = partial
                check([r[11:13] for r in partial] == [["MEC-01", "PAR-01"], ["MON-02", "PRG-02"]],
                      f"{base}: identify the two copies in the industrial review")
                states = ("Cerrada", "Pendiente") if lang == "ES" else ("Itxita", "Egiteke")
                check("ACT-MEC-017" in closed[6] and "ACT-MEC-017" not in pending[6],
                      f"{base}: identify the signed record for the accepted supplier only")
                check(closed[0] == pending[0] and closed[0].startswith("A01 ") and all(closed[:-1]) and not closed[-1]
                      and (closed[8], pending[8]) == states
                      and all(pending[:9]) and closed[9] == closed[10] == pending[10] and not pending[9]
                      and all(row[5] != row[6] for row in partial)
                      and all(closed[i] != pending[i] for i in (1, 2, 5, 6, 7, 8)),
                      f"{base}: the second A01 supplier must stay open")
                internal, date_format = (("Próxima comprobación interna", "%d/%m/%Y") if lang == "ES" else
                                         ("Hurrengo barne-egiaztapena", "%Y/%m/%d"))
                check(title[-1] == internal and datetime.strptime(pending[-1], date_format)
                      > datetime.strptime(pending[10], date_format),
                      f"{base}: schedule the workshop check after the supplier review")
                followup, _ = csv_rows(assets / "MKDL_Revision_Trimestral.csv")
                check([title[i] for i in (0, 3, 6, 7, 8, 9, 10)] == [followup[i] for i in (1, 6, 3, 4, 8, 9, 10)],
                      f"{base}: check tracking fields against the example")
                check("/assets/" + pair in page.links, f"Missing {pair}")
                with ZipFile(assets / pair) as original:
                    expected = members if lang == "EU" else members | {"LEEME.txt"}
                    check(sorted(original.namelist()) == sorted(expected), f"Unexpected provider files in {pair}")
                    for member in members:
                        check(kit.read(annex + "A01/" + member) == original.read(member), member)
                matrix = (assets / "MKDL_Matriz_Sintetica.csv").read_text(encoding="utf-8-sig")
                source = csv.DictReader(StringIO(matrix), delimiter=";")
                for row, item in zip(rows[1:], source, strict=True):
                    check(row[1].split()[0] == item["ID"] and row[4] == item[rows[0][4]], row[1])
                    if item["ID"] == "A04":
                        due, resources, request, approval = (
                            ("Plazo o condición", "Recursos estimados", "pedir oferta", "autorizar por separado")
                            if lang == "ES" else
                            ("Epea edo baldintza", "Aurreikusitako baliabideak", "eskaintza eskatzeko", "baimena bereizita")
                        )
                        check(request in item[due] and request in row[3] and approval in item[resources],
                              f"{base}: request the A04 quote before authorising each phase")
                actions = {r[1].split()[0]: r[3] for r in rows[1:]}
                criteria = (("evidencia de conservación", "prueba aparte") if lang == "ES"
                            else ("gorde dela frogatu", "beste proba bat"))
                check(all(s in actions["A01"] for s in criteria), f"{base}: distinguish retention from recovery")
                owners = assignments(assets / "MKDL_Catalogo_Recuperacion.csv", lang)
                check(owners == assignments(assets / "MKDL_Catalogo_Proveedor.csv", lang),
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


# A price request must preserve the difference between confirmed scope and open questions.
APPLICABILITY_EU = {
    "Aplicable en el escenario": "Kasu honetan aplikagarria",
    "Pendiente de confirmar con fabricante": "Fabrikatzailearekin baieztatzeke",
    "Aplicabilidad por validar": "Aplikagarritasuna balioztatzeke",
    "Dependencia por determinar": "Mendekotasuna zehazteke",
    "Recorrido declarado; aplicabilidad por validar": "Ibilbidea adierazita, aplikagarritasuna balioztatzeke",
    "Pendiente de confirmar si es gestionable": "Kudeagarria den baieztatzeke",
}


def csv_rows(file):
    with file.open(encoding="utf-8-sig", newline="") as src:
        title, *items = csv.reader(src, delimiter=";")
    check(len(set(title)) == len(title) and all(title), f"Invalid headers in {file.name}")
    check(items and all(len(row) == len(title) for row in items), f"Invalid rows in {file.name}")
    return title, items


def assignments(path, lang):
    title, rows = csv_rows(path)
    id_key, brief_key = ("ID objeto", "Pliego correspondiente") if lang == "ES" else (
        "Objektuaren IDa", "Baldintza-agiria")
    owners = {r[title.index(id_key)]: r[title.index(brief_key)] for r in rows}
    check(len(owners) == len(rows) and owners, f"{path}: missing or duplicate objects")
    return owners


def check_ot_pair(es, eu, parser):
    # Compare invariant fields across translations, including descriptions of scope
    # (confirmed applicability vs uncertainty) in both versions of the catalogue.
    fields = {
        "Matriz_Sintetica": (1, 2, 18, 19, 20, 21, 22, 23),
        "Inventario_Sintetico": (0,),
        "Comprobaciones_Sinteticas": (0, 6),
        "Evidencias_Sinteticas": (0, 3),
        "Encargos_Proveedor": (1,),
        "Catalogo_Recuperacion": (1, 2, 8, 11, 12, 13, 14, 16, 17),
        "Catalogo_Proveedor": (1, 2, 10, 11, 12, 13, 15, 16),
        "Revision_Trimestral": (1, 7, 9, 10),
    }
    for stem, indexes in fields.items():
        name = f"MKDL_{stem}.csv"
        es_title, original = csv_rows(es / name)
        eu_title, translated = csv_rows(eu / name)
        check(len(es_title) == len(eu_title) and es_title != eu_title, f"Translate {name}")
        if stem == "Revision_Trimestral":
            check(len(es_title) == 11 and es_title[10] == "Fecha de revisión acordada"
                  and eu_title[10] == "Adostutako berrikuspen-data" and len(original) == 4
                  and all(not row[10] for row in original), f"Check the blank review dates in {name}")
        for src, dst in zip(original, translated, strict=True):
            check(all(src[i] == dst[i] for i in indexes), f"Outdated references in {name}")
            if stem == "Catalogo_Proveedor" and src[1] == "OR24":
                check(src[10] == "A02" and all(word in src[14] for word in
                      ("identidad", "ticket", "autorización", "ventana", "A02"))
                      and all(word in dst[14] for word in ("Identitatea", "tiketa", "baimena", "sarbide-tartea", "A02")),
                      f"{name}: OR24 closes on reconciliation of access records under A02")
            if stem == "Matriz_Sintetica":
                check(src[24] == "Pendiente de asignar tras aprobación" and dst[24] == "Onartu ondoren esleitzeke",
                      f"Wrong next review for {src[2]}")
            if stem.startswith("Catalogo_"):
                check(APPLICABILITY_EU.get(src[4]) == dst[4], f"Wrong applicability in {name}: {src[1]}")
    # The supplier copy omits the evidence column and redacts two locations and one internal action.
    for assets in (es, eu):
        _, internal = csv_rows(assets / "MKDL_Catalogo_Recuperacion.csv")
        _, external = csv_rows(assets / "MKDL_Catalogo_Proveedor.csv")
        for full, public in zip(internal, external, strict=True):
            for i, value in enumerate(full[:8] + full[9:]):
                if (i == 5 and full[1] in ("OR01", "OR02")) or (i == 8 and full[1] == "OR24"):
                    continue
                check(value == public[i], f"{full[1]}: inconsistent provider field {i}")
            check(not re.search(r"\bE\d\d\b|A0\d\.\d", " ".join(public)), f"{full[1]}: internal reference")
    for old, new in (("MKDL_Catalogo_Proveedor.csv", "MKDL-A01-EU.csv"),
                     ("MKDL_Pliego_A01.pdf", "MKDL-A01-EU.pdf"),
                     ("MKDL_Pliego_A04.pdf", "MKDL-A04-EU.pdf"),
                     ("MKDL_Encargo_A01.zip", "MKDL-A01-EU.zip"),
                     ("MKDL_Revision_Trimestral.csv", "MKDL-Jarraipena-EU.csv")):
        check((eu / old).read_bytes() == (eu / new).read_bytes(), f"Outdated references in {new}")
    for original in es.glob("MKDL_*"):
        check(original.read_bytes() != (eu / original.name).read_bytes(), f"Untranslated {original.name}")
    for assets, lang in ((es, "es"), (eu, "eu")):
        with ZipFile(assets / "MKDL_Muestra_Sintetica.zip") as offline:
            page = parser()
            page.feed(offline.read("muestra-ot-check.html").decode())
            page.close()
            check(page.lang == lang and page.headings == 1, f"Offline report language {lang}")
            check(offline.testzip() is None and len(set(offline.namelist())) == len(offline.namelist()),
                  f"Invalid offline ZIP {lang}")
            for link in page.links:
                target = urlsplit(link)
                if target.fragment:
                    check(target.fragment in page.ids, f"Offline fragment {link}")
                if target.path and not target.netloc:
                    check(target.path in offline.namelist(), f"Offline file missing: {link}")
            required = {"MKDL_Ejemplo_Informe_Gerencia.pdf", "MKDL_Decisiones_y_Plan.pdf", "MKDL_Pliego_A02.pdf"}
            check(f"assets/MKDL-A01-10S-{lang.upper()}.csv" in page.links, f"Offline follow-up {lang}")
            for action in ("A01", "A02"):
                check(all(f"assets/MKDL-{action}-{lang.upper()}.{ext}" in page.links for ext in ("docx", "txt")),
                      f"Offline {action} worksheets {lang}")
            check(all(f"assets/MKDL-A04-{lang.upper()}.{ext}" in page.links for ext in ("docx", "txt")),
                  f"Offline A04 worksheets {lang}")
            check(all("assets/" + name in offline.namelist() for name in required), f"Offline report {lang}")
            css = (es / "site.css").read_bytes().replace(b"/assets/fonts/", b"fonts/")
            check(offline.read("assets/site.css") == css, f"Stale offline CSS {lang}")
            for font in ("Barlow-Regular.ttf", "Barlow-SemiBold.ttf", "OFL.txt"):
                check(offline.read("assets/fonts/" + font) == (assets / "fonts" / font).read_bytes(), font)
                if font.endswith(".ttf"):
                    check(f"url('fonts/{font}')".encode() in css, f"Offline font reference {font}")
            for name in offline.namelist():
                if name.startswith("assets/") and name != "assets/site.css":
                    check(offline.read(name) == (assets / name.removeprefix("assets/")).read_bytes(), f"Stale {name}")


def check_home(html, page, parser, domain, service, software, diagnosis):
    spanish = domain == "mkdl.jp"
    language = "ES" if spanish else "EU"
    titles = (("Revisión documental", "Diagnóstico de Ciberseguridad Industrial", "Pruebas de seguridad de software") if spanish else
              ("Dokumentuen berrikuspena", "Zibersegurtasun industrialaren diagnostikoa", "Softwarearen segurtasun-probak"))
    more = "Ver más" if spanish else "Gehiago ikusi"
    catalog = "/servicios.html" if spanish else "/zerbitzuak.html"
    check(catalog in page.links, f"{domain}: keep the full price list accessible from home")
    block = html.partition('id="servicio"')[2].partition('</section>')[0]
    choices = parser()
    choices.feed(block)
    choices.close()
    targets = [f"/{slug}.html" for slug in (service, "ot-check", software)]
    check(choices.links == targets, f"{domain}: one link per service on the home page")
    check("€" not in html and "download" not in block, f"{domain}: keep prices and downloads off the cards")
    check(f'id="result-ot">{diagnosis}</p>' in block, f"{domain}: missing diagnosis description on home")
    for href, title in zip(targets, titles, strict=True):
        card = block.partition(f'href="{href}"')[2].partition('</a>')[0]
        check(title in card and more in card, f"{domain}: check service title and action for {href}")
    check("acta" in page.ids and "/muestra-ot-check.html#a04" in page.links,
          f"{domain}: keep the recovery link and its home page anchor")
    check(all(f'/assets/MKDL-A04-{language}.{ext}' in page.links for ext in ("docx", "txt")),
          f"{domain}: offer both editable A04 formats")


def check_offer_names(html, url, lang, prices, tax, *, diagnosis, software):
    offers = []
    if diagnosis:
        offers.extend([
            ("start", "Diagnóstico inicial", "Hasierako diagnostikoa"),
            ("industrial", "Diagnóstico ampliado", "Diagnostiko zabaldua"),
            ("follow", "Diagnóstico con seguimiento", "Jarraipendun diagnostikoa"),
        ])
    if software:
        offers.extend([
            ("test", "Prueba de intrusión de un módulo", "Modulu bateko sartze-proba"),
            ("extended", "Prueba de intrusión de dos módulos", "Bi moduluko sartze-proba"),
        ])
    rows = re.findall(r'<article class="row"[^>]*>(.*?)</article>', html, re.S)
    for sku, es_name, eu_name in offers:
        label = es_name if lang == "es" else eu_name
        matching = [row for row in rows if f"<h3>{label}</h3>" in row]
        amount = f"{prices[sku]:,}".replace(",", ".") + tax
        check(len(matching) == 1 and f"<strong>{amount}</strong>" in matching[0],
              f"{url}: expected one {label} at {amount}")


def main(es, eu):
    roots = {"mkdl.jp": es, "mkdl.eus": eu}
    parser = run_path(str(es / "scripts/package-site.py"))["Page"]
    prices = json.loads((es / "scripts/catalog/prices.json").read_text())
    expected = Counter(f"{amount:,}".replace(",", ".") for amount in prices.values())
    for target in ("_site", "_site-cloudflare"):
        sites = {domain: root / target for domain, root in roots.items()}
        pages = {}
        for domain, folder in sites.items():
            lang = "es" if domain == "mkdl.jp" else "eu"
            source = json.loads((es / "scripts/catalog" / f"{lang}.json").read_text(encoding="utf-8"))
            name, diagnosis, _ = source["groups"][1]
            check(source["cards"]["ot"][0] == name, f"{domain}: inconsistent social card title")
            service = "documentacion" if domain == "mkdl.jp" else "dokumentazioa"
            tax = " € + IVA" if domain == "mkdl.jp" else " € + BEZa"
            software = "pruebas-software" if domain == "mkdl.jp" else "segurtasun-probak"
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
                company = 'href="https://www.linkedin.com/company/mkdl/"'
                main, _, footer = html.partition('<footer class="site-footer">')
                check(footer.count(company) == 1, f"{url}: expected one company LinkedIn link in the footer")
                if path.name in ("blog.html", "bloga.html", "sobre-mkdl.html", "guri-buruz.html"):
                    check(company in main, f"{url}: missing MKDL LinkedIn page in the main content")
                if path.name in ("sobre-mkdl.html", "guri-buruz.html"):
                    intro = main.partition('<p class="lead">')[2].partition('</p>')[0]
                    check("MKDL" in intro and "Mysthrala Kurogane Defense Labs" in intro,
                          f"{url}: explain the MKDL initials in the introduction")
                    check("https://www.linkedin.com/in/tears-mysthrala/" in page.links,
                          f"{url}: keep Kalista's profile distinct from the company page")
                if path.name != "404.html":
                    public.add(url)
                    links = [s for s in page.links if s.startswith("mailto:")]
                    recipient = "security" if path.name == "security-policy.html" else "mysthrala"
                    check(links and all(urlsplit(s).path == recipient + "@" + domain for s in links), url)
                if path.name == "index.html":
                    check_home(html, page, parser, domain, service, software, diagnosis)
                overview = path.name in ("servicios.html", "zerbitzuak.html")
                if overview or path.name in ("ot-check.html", f"{software}.html"):
                    check_offer_names(main, url, lang, prices, tax,
                                      diagnosis=overview or path.name == "ot-check.html",
                                      software=overview or path.name == f"{software}.html")
                if overview:
                    listing = main.partition('<section id="ot"')[2].partition('</section>')[0]
                    check(f'href="/ot-check.html"><span>{name}</span>' in listing and diagnosis in listing,
                          f"{url}: check diagnosis title, link and description")
                if path.name == "muestra-ot-check.html":
                    chapters = html.split('<details class="chapter">')[1:]
                    check(len(chapters) == 12, f"{url}: expected eleven chapters and the appendices")
                    for part in chapters[:-1]:
                        chapter = part.partition("</details>")[0]
                        check(chapter.count('href="#indice"') == 1, f"{url}: one return link per chapter")
                    check({"indice", "decision", "comprobaciones", "plan", "evidencias", "aceptacion"} <= set(page.ids),
                          f"{url}: keep the direct links to the report sections")
                if path.name == f"{service}.html":
                    lead_time = "24 días naturales" if domain == "mkdl.jp" else "24 egun natural"
                    examples = {"/muestra-respuesta.html#plazo", "/muestra-respuesta.html#ejemplo-contratacion",
                                "/muestra-ot-check.html#a04"}
                    check(lead_time in html and examples <= set(page.links), f"{url}: check example timing and links")
                if path.name == "ot-check.html":
                    cta = "Consultar el diagnóstico" if lang == "es" else "Galdetu diagnostikoari buruz"
                    for part in (f"<title>{name} | MKDL</title>", f"<h1>{name}</h1>",
                                 f'<p class="lead">{diagnosis}</p>', f'href="#contacto">{cta}</a>',
                                 f'name="description" content="{diagnosis}"',
                                 f'property="og:title" content="{name} | MKDL"',
                                 f'property="og:description" content="{diagnosis}"'):
                        check(part in html, f"{url}: missing {part}")
                    check(any(f"subject=MKDL | {name} | " in unquote(link) for link in links),
                          f"{url}: check consultation subject")
                    for anchor, sku in (("start", "start"), ("industrial", "industrial"), ("follow-up", "follow")):
                        row = html.partition(f'id="{anchor}"')[2].partition("</article>")[0]
                        amount = f"{prices[sku]:,}".replace(",", ".") + tax
                        check(amount in row, f"{url}: check #{anchor} and {amount}")
                if path.name == "muestra-respuesta.html":
                    if domain == "mkdl.eus":
                        check("Zer datu berreskuratu behar ditugu" in html,
                              f"{url}: check who recovers the data in the buyer draft")
                    block = html.partition('id="ejemplo-contratacion"')[2].partition('id="autorizacion"')[0]
                    note = "la respuesta y el extracto aprobados" if domain == "mkdl.jp" else (
                        "onartutako erantzuna eta erregistro-zatia")
                    check(note in html.partition('id="descargas"')[2].partition("</section>")[0],
                          f"{url}: identify what may be shared with the buyer")
                    start = f'{prices["documents"]:,}'.replace(",", ".")
                    check(start + tax in block, f"{url}: current tariff missing beside the historical quote")
                if path.name == f"{software}.html":
                    check("/muestra-software.html#cobertura" in page.links, f"{url}: missing example coverage")
                    total = f'{prices["extended"] + prices["verify"]:,}'.replace(",", ".") + tax
                    limit = ("hasta cinco hallazgos originales" if domain == "mkdl.jp" else
                             "gehienez bost jatorrizko aurkikuntza")
                    terms = html.partition('id="ampliado"')[2].partition("</p>")[0]
                    check(total in terms and limit in terms, f"{url}: check combined price and verification limit")
                    no_findings = "si no hay hallazgos" if domain == "mkdl.jp" else "aurkikuntzarik ez badago"
                    check(no_findings in html.lower(), f"{url}: explain delivery without findings")
                    acceptance = (("reunión de entrega", "adenda firmada", "estado de cada hallazgo")
                                  if domain == "mkdl.jp" else
                                  ("aurkezteko bilera", "eranskin sinatua", "ixteko irizpidea"))
                    check(all(term in html for term in acceptance), f"{url}: missing order acceptance terms")
                    choices = (("todos los hallazgos", "selección priorizada", "límite de gasto")
                               if domain == "mkdl.jp" else
                               ("aurkikuntza guztiak", "lehentasunen arabera", "Gastu-muga"))
                    check(any(all(term in unquote(link) for term in choices) for link in links),
                          f"{url}: ask about verification requirements and spending limit")
                if path.name in ("servicios.html", "zerbitzuak.html"):
                    amounts = Counter(re.findall(r"([\d.]+) €(?:-tik)? \+ (?:IVA|BEZa)", html))
                    check(amounts == expected, f"{url}: unexpected prices {amounts}")
                    rows = html.split('<article class="row"')[1:]
                    check(len(rows) == len(prices), f"{url}: expected one row per price")
                    for fragment in rows:
                        row = fragment.partition("</article>")[0].partition("<details")[0]
                        check('<div class="scope-text">' in row and '<div class="amount">' in row and "€" in row,
                              f"{url}: keep scope and prices outside optional material")
            check(public == listed and public, f"{domain}: sitemap differs from the packaged pages")
            specific = {link for link in pages[f"https://{domain}/{service}.html"].links if link.startswith("mailto:")}
            reference = ("Referencia de cada pregunta del cuestionario" if domain == "mkdl.jp" else
                         "Galdera bakoitzaren erreferentzia")
            check(any(reference in unquote(link) for link in specific), f"{domain}: missing question references")
            home_mail = {link for link in pages[f"https://{domain}/"].links if link.startswith("mailto:")}
            check(specific and specific < home_mail, f"{domain}: keep both general and documentary enquiries")
            contact, catalog = ("contacto", "servicios") if domain == "mkdl.jp" else ("kontaktua", "zerbitzuak")
            language = "ES" if domain == "mkdl.jp" else "EU"
            for name in (service, catalog, "muestra-respuesta"):
                check(f"/assets/MKDL-HOM-{language}.pdf" in pages[f"https://{domain}/{name}.html"].links,
                      f"{domain}/{name}: missing supplier sheet")
            for name in (service, catalog, "muestra-respuesta", "detalle-servicio"):
                links = pages[f"https://{domain}/{name}.html"].links
                check(all(f"/assets/MKDL-RD-{language}-{kind}-001.csv" in links for kind in ("AC", "CO")),
                      f"{domain}/{name}: link both questionnaires")
            check(f"/assets/MKDL-OT-{language}.zip" in pages[f"https://{domain}/ot-check.html"].links,
                  f"{domain}: missing OT kit on the service page")
            for name in ("ot-check", catalog):
                industrial = (folder / f"{name}.html").read_text("utf-8").partition('id="industrial"')[2]
                check(f'/assets/MKDL-A01-10S-{language}.csv' in industrial.partition("</article>")[0],
                      f"{domain}/{name}: link the two-provider example from the expanded diagnosis")
            guided = {s for name in (service, "ot-check", software)
                      for s in pages[f"https://{domain}/{name}.html"].links if s.startswith("mailto:")}
            check(len(guided) == 3, f"{domain}: expected three distinct service enquiries")
            for slug in ("index", contact, catalog):
                html = (folder / f"{slug}.html").read_text(encoding="utf-8")
                section = parser()
                block = html.partition('id="contacto"')[2].partition("</section>")[0]
                section.feed(block)
                section.close()
                check(all(f"/assets/MKDL-A04-{language}.{ext}" in section.links for ext in ("docx", "txt")),
                      f"{domain}/{slug}: add both editable A04 files to contact")
                check("/muestra-respuesta.html#autorizacion" in section.links
                      and ("sin adjuntos" if language == "ES" else "eranskinik gabe") in block,
                      f"{domain}/{slug}: explain when to authorise access to originals")
                check(("apartado 1" if language == "ES" else "1. atala") in block
                      and ("otra autorización por escrito" if language == "ES" else "beste idatzizko baimen") in block,
                      f"{domain}/{slug}: separate the initial documentary permission from software testing")
                mail = {s for s in section.links if s.startswith("mailto:")}
                check(guided < mail, f"{domain}/{slug}: expected guided and general enquiries in contact")
            check_samples(folder, pages, domain)

        check_ot_pair(sites["mkdl.jp"] / "assets", sites["mkdl.eus"] / "assets", parser)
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
