"""Common OT report structure. The identifiers also serve as stable links in both languages."""

import json
from html import escape as esc
from pathlib import Path


def service_name(lang):
    source = Path(__file__).with_name(f"{lang}.json")
    return json.loads(source.read_text("utf-8"))["groups"][1][0]


def industrial_followup(lang):
    """Independent fictional review, ten weeks after delivery on 2026-11-02."""
    if lang == "es":
        return [
            ["A01 · Copias (ficticio)", "Mecanizado", "Proveedor A", "Responsable de mecanizado", "11/01/2027",
             "Acta firmada con versión, ubicación y custodio de la copia de parámetros.",
             "El proveedor A entrega el acta firmada ACT-MEC-017 con los tres datos.",
             "Aceptar la conservación de esta copia. La recuperación requiere una prueba aparte.",
             "Cerrada", "11/01/2027", "11/01/2027", "MEC-01", "PAR-01", ""],
            ["A01 · Copias (ficticio)", "Montaje", "Proveedor B", "Responsable de montaje", "11/01/2027",
             "Acta firmada con versión, ubicación y custodio de la copia de programas.",
             "Inventario de programas sin versión ni ubicación de la copia.",
             "Pedir al proveedor B el acta firmada con versión, ubicación y custodio. Si falta en la próxima comprobación interna, reclamarla y mantener abierta la fila.",
             "Pendiente", "", "11/01/2027", "MON-02", "PRG-02", "18/01/2027"],
        ]
    if lang == "eu":
        return [
            ["A01 · Kopiak (fikziozkoa)", "Mekanizazioa", "A hornitzailea", "Mekanizazioko arduraduna", "2027/01/11",
             "Akta sinatua, parametroen kopiaren bertsioa, kokapena eta zaintzailea jasotzen dituena.",
             "A hornitzaileak hiru datuak jasotzen dituen ACT-MEC-017 akta sinatua entregatu du.",
             "Onartu kopia gorde dela. Leheneratzea egiaztatzeko beste proba bat behar da.",
             "Itxita", "2027/01/11", "2027/01/11", "MEC-01", "PAR-01", ""],
            ["A01 · Kopiak (fikziozkoa)", "Muntaketa", "B hornitzailea", "Muntaketako arduraduna", "2027/01/11",
             "Akta sinatua, programen kopiaren bertsioa, kokapena eta zaintzailea jasotzen dituena.",
             "Programen inbentarioa, kopiaren bertsiorik eta kokapenik gabe.",
             "Eskatu B hornitzaileari bertsioa, kokapena eta zaintzailea jasotzen dituen akta sinatua. Hurrengo barne-egiaztapenean akta falta bada, eskatu berriro eta utzi errenkada irekita.",
             "Egiteke", "", "2027/01/11", "MON-02", "PRG-02", "2027/01/18"],
        ]
    raise ValueError(lang)


def p(t):
    return {"type": "p", "text": t}


def h(t, id=None):
    return {"type": "h3", "text": t, "id": id}


def dl(items):
    return {"type": "dl", "items": items}


def tbl(headers, rows, widths):
    return {"type": "table", "headers": headers, "rows": rows, "widths": widths}


def refs(ids):
    return {"type": "sources", "ids": ids}


def chapters(case, t=str):
    sections = []

    def section(id, title, blocks):
        sections.append({"id": id, "title": title, "blocks": blocks})

    section(
        "decision",
        t("Decisión para gerencia"),
        [
            p(case.PURPOSE),
            p(case.SUMMARY),
            tbl(
                [t("Orden y encargo"), t("Responsable de cierre y plazo")],
                [
                    [a["rank"] + ". " + a["id"] + " " + a["title"], a["owner"] + ". " + a["due"] + "."]
                    for a in case.actions
                ],
                [0.50, 0.50],
            ),
            p(
                t(
                    "Compromiso solicitado: A03, unas 1,5 h internas; A01, 2 a 4 h para localizar y revisar; A02, 1 a 2 h de coordinación. Son estimaciones del escenario. Para A01, A02 y A04 se pide presupuesto técnico separado antes de autorizar cambios o ensayos."
                )
            ),
            p(
                t(
                    "A02.0 es un paso propuesto al cliente del 26 al 30/10/2026, no iniciado, sin esperar presupuesto: confirmar habilitación y revisar los registros conservados de VPN, puesto de salto y cuenta local de todo el periodo disponible, como mínimo desde la última ventana autorizada, contrastando cada sesión con su ticket y ventana; si procede, aplicar el procedimiento vigente con soporte alternativo acordado. Un uso no autorizado se deriva al procedimiento de incidentes de la empresa, fuera del diagnóstico. El resto de A02 puede seguir después de conservar el paquete. La asignación es propuesta: gerencia debe designar una persona por rol. A03 puede avanzar en paralelo con A01 y A02. Si sólo se dispone de una franja de trabajo, se prepara la respuesta con plazo sin prometer que las mejoras estén terminadas."
                )
            ),
        ],
    )
    section(
        "compromiso",
        t("Recursos y condiciones de la decisión"),
        [
            p(case.BUSINESS),
            p(case.OBJECTIVES),
            tbl(
                [t("Encargo"), t("Recursos que se pide autorizar")],
                [[a["id"], a["resources"]] for a in case.actions],
                [0.14, 0.86],
            ),
            p(
                t(
                    "Las estimaciones pertenecen a este escenario, no a una medición de Kalista ni a una tarifa de proveedor. Solicitar presupuesto no autoriza el trabajo técnico. Aplazar A01 mantiene incierta la reconstrucción; aplazar A02 deja sin resolver atribución y ventana; A04 depende de ambos y de producción."
                )
            ),
        ],
    )
    section(
        "perimetro",
        t("Proceso, dependencias y alcance"),
        [
            p(case.SCOPE),
            p(
                t(
                    "Mapa funcional ficticio basado en E06. Describe dependencias de trabajo; no acredita una topología física o aislamiento efectivo."
                )
            ),
            refs(["E06"]),
            tbl(
                [t("Paso"), t("Trabajo y dependencias"), t("Consecuencia a considerar")],
                [[f[0], f[1] + t(" Activos: ") + f[2] + ".", f[3]] for f in case.flow],
                [0.18, 0.42, 0.40],
            ),
            p(case.METHOD),
            p(case.EXCLUSIONS),
            p(
                t(
                    "La vía de soporte y transferencia se recoge como declaración en E13. Debe contrastarse con registros antes de aprobar una arquitectura o una sesión. El alcance documental y el alcance de una prueba técnica son distintos."
                )
            ),
        ],
    )
    section(
        "recuperacion",
        t("Catálogo de recuperación propuesto por MKDL"),
        [
            p(
                t(
                    "El CSV Catálogo de recuperación contiene una fila por objeto con aplicabilidad, ubicación, custodia, evidencia y cierre pendiente. La tabla siguiente resume los seis activos. Por cada activo se concreta qué conservar y qué falta confirmar. El catálogo es la entrada de A01, no una lista que deba inventar el cliente. El mantenedor confirma qué objetos existen y qué procedimiento admite el fabricante."
                )
            ),
            tbl(
                [t("Activo y contenido"), t("Estado, responsable y siguiente comprobación")],
                [
                    [
                        r[0] + ": " + r[1],
                        r[2] + t(" Responsable: ") + r[3] + ". " + r[4] + t(" Fuentes: ") + r[5] + ".",
                    ]
                    for r in case.recovery
                ],
                [0.45, 0.55],
            ),
        ],
    )
    section(
        "inventario",
        t("Funciones y dependencias del inventario"),
        [
            tbl(
                [t("Activo y función"), t("Dependencia y responsable")],
                [
                    [a[0] + ". " + a[1] + ": " + a[2], a[3] + t(" Responsable: ") + a[4] + "."]
                    for a in case.assets
                ],
                [0.52, 0.48],
            )
        ],
    )
    b = []
    for c in case.checks:
        target = next(s["blocks"] for s in sections if s["id"] == "perimetro") if c["id"] == "C06" else b
        target.extend(
            [
                h(c["id"] + ". " + c["title"], c["id"].lower()),
                dl(
                    [
                        (t("Estado"), c["state"]),
                        (t("Método"), c["method"]),
                        (t("Resultado del escenario"), c["result"]),
                        (t("Límite"), c["limit"]),
                    ]
                ),
                refs(c["sources"]),
            ]
        )
    b.insert(
        0,
        p(
            t(
                "C01 integra la comparación del programa y la selección registrada que antes se separaba como C02. Se conserva la numeración restante para mantener la trazabilidad."
            )
        ),
    )
    section("comprobaciones", t("Comprobaciones y resultados"), b)
    b = [
        p(
            t(
                "El orden combina un compromiso de respuesta, conservación antes de cambios y dependencias de ejecución. Cada encargo tiene un único rol que responde del cierre y participantes distintos para realizar el trabajo. Se asignan personas antes de aprobarlo."
            )
        )
    ]
    for a in case.actions:
        b.extend(
            [
                h(a["id"] + ". " + a["title"], "accion-" + a["id"].lower()),
                dl(
                    [
                        (t("Responsable de cierre propuesto"), a["owner"]),
                        (t("Trabajo que encargar"), a["task"]),
                        (t("Evidencia de cierre"), a["proof"]),
                        (t("Estado"), a["status"]),
                    ]
                ),
                refs(a["sources"]),
            ]
        )
    section("plan", t("Plan de trabajo y criterio de cierre"), b)
    b = [
        p(
            t(
                "Borrador del escenario para aprobación de gerencia. No enviado ni aceptado por un comprador. Sólo se comunicarán fechas de pruebas o cambios después de acordarlas con quienes ejecutarán esos trabajos."
            )
        )
    ]
    for title, text, ids in case.responses:
        b.extend([h(title), p(text), refs(ids)])
    b.extend(
        [
            h(t("Pendientes y responsables")),
            tbl(
                [t("Pendiente"), t("Quién lo resuelve y con qué evidencia")],
                [
                    [u[0] + ". " + u[1], u[2] + ". " + u[4] + t(" Acción: ") + u[3] + "."]
                    for u in case.uncertainties
                ],
                [0.34, 0.66],
            ),
        ]
    )
    section("respuesta", t("Respuesta externa para aprobación e incertidumbres internas"), b)
    section(
        "seguimiento",
        t("Ejemplo de una revisión trimestral"),
        [
            p(
                t(
                    "Continuación enteramente ficticia, tres meses después del diagnóstico. S01 a S04 son entradas inventadas para esta demostración, no hechos posteriores observados. No acreditan que el servicio se haya prestado."
                )
            ),
            tbl(
                [t("Acción y cambio"), t("Evidencia recibida y decisión")],
                [
                    [
                        r[0] + ": " + r[1],
                        r[2]
                        + " "
                        + r[3]
                        + t(" Rol responsable: ")
                        + next(a["owner"].split(",")[0] for a in case.actions if a["id"] == r[0])
                        + t(
                            ". Persona designada por gerencia en el escenario ficticio (nombre omitido). Fecha objetivo ficticia: 05/02/2027. Estado: abierto; pendiente de evidencia de cierre."
                        ),
                    ]
                    for r in case.followup
                ],
                [0.48, 0.52],
            ),
            p(
                t(
                    "La entrega trimestral distingue cambios, evidencias suficientes, pendientes y la siguiente decisión. Incluye preparar y analizar estos documentos, actualizar la matriz y la reunión de hasta 45 minutos. No equivale a soporte entre revisiones ni a una prueba técnica. La fecha de cierre sólo se cumplimenta al aceptar su evidencia."
                )
            ),
        ],
    )
    b = [
        p(
            t(
                "Fuentes del ejercicio en orden de identificación. Las fechas distinguen el documento, el cambio y la revisión: una copia reciente de un archivo antiguo no cambia su contenido."
            )
        )
    ]
    for e in case.evidence:
        b.extend(
            [
                h(e["id"] + ". " + e["title"], "evidencia-" + e["id"].lower()),
                dl(
                    [
                        (t("Tipo y procedencia"), e["kind"] + ". " + e["source"]),
                        (t("Fecha"), e["date"]),
                        (t("Participante del escenario"), e["author"]),
                        *e["fields"],
                        (t("Conclusión respaldada"), e["supports"]),
                        (t("Alcance de esta fuente"), e["limit"]),
                    ]
                ),
            ]
        )
        related = [
            a
            for a in case.actions
            if e["id"] in a["sources"]
            or any(e["id"] in c["sources"] for c in case.checks if c["id"] in a["checks"])
        ]
        if related:
            b.append({"type": "related", "ids": [a["id"] for a in related]})
    section("evidencias", t("Anexo de evidencias legibles"), b)
    section(
        "aceptacion",
        t("Devolución y aceptación de la entrega"),
        [p(case.DELIVERY), {"type": "list", "items": case.acceptance}],
    )
    return sections


def block_html(b, case, lang="es"):
    eu = lang == "eu"
    t = b["type"]
    if t == "p":
        return "<p>" + esc(b["text"]) + "</p>"
    if t == "h3":
        return "<h3" + (f' id="{b["id"]}"' if b.get("id") else "") + ">" + esc(b["text"]) + "</h3>"
    if t == "dl":
        return "<dl>" + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in b["items"]) + "</dl>"
    if t == "list":
        return "<ul>" + "".join("<li>" + esc(v) + "</li>" for v in b["items"]) + "</ul>"
    if t == "sources":
        return (
            '<p class="sample-source">'
            + ("Iturriak: " if eu else "Fuentes: ")
            + ", ".join(
                f'<a href="#evidencia-{e.lower()}">{esc(case.evidence_by_id[e]["title"])} ({e})</a>'
                for e in b["ids"]
            )
            + ".</p>"
        )
    if t == "related":
        return (
            '<p class="sample-source">'
            + ("Itzuli planera: " if eu else "Volver al plan: ")
            + ", ".join('<a href="#accion-' + aid.lower() + '">' + aid + "</a>" for aid in b["ids"])
            + ".</p>"
        )
    if t == "table":
        return (
            '<div class="sample-table" role="region" tabindex="0" aria-label="'
            + ("Taula: " if eu else "Tabla: ")
            + esc(b["headers"][0], quote=True)
            + '"><table role="table"><thead role="rowgroup"><tr role="row">'
            + "".join('<th scope="col" role="columnheader">' + esc(v) + "</th>" for v in b["headers"])
            + '</tr></thead><tbody role="rowgroup">'
            + "".join(
                '<tr role="row">'
                + "".join(
                    '<td role="cell"><span class="cell-label" aria-hidden="true">'
                    + esc(label)
                    + "</span>"
                    + esc(v)
                    + "</td>"
                    for label, v in zip(b["headers"], row)
                )
                + "</tr>"
                for row in b["rows"]
            )
            + "</tbody></table></div>"
        )
    raise ValueError(t)


def supplier_requests(case):
    return {
        "A01": [
            ("Destinatarios y reparto", case.supplier_repartition("A01")),
            (
                "Trabajo solicitado",
                "Validar aplicabilidad del catálogo adjunto por objeto. Identificar lo ya conservado, resolver con mantenimiento e ingeniería la revisión válida de los parámetros CNC y presupuestar por separado la exportación o reconstrucción de lo que falte. Para cada objeto indicar paquete, versión, compatibilidad, procedimiento, custodia y evidencia de conservación; mantener abierto lo no resuelto.",
            ),
            (
                "Punto de partida disponible",
                "Se dispone de transcripciones ficticias de un programa P-204 revisión C y su copia coincidente. La copia de Parámetros CNC M-01 es revisión 1, anterior al cambio MNT-021 a revisión 2; otros dos extractos del mismo objeto llevan etiqueta revisión 2 pero distinto contenido. No seleccionar por nombre ni fecha. No se han aportado paquete CNC completo, imagen de puestos, proyecto CAM, licencias, configuración de red o procedimiento de reposición. El cliente facilitará las fuentes autorizadas por canal acordado, no credenciales.",
            ),
            (
                "Resultado solicitado",
                "Presupuesto desglosado por proveedor y objeto, separando validación, localización y generación de material. Adjuntar tabla de cobertura con estado, evidencia, pendientes y responsable de cada interfaz. Una copia documental no acredita restauración.",
            ),
        ],
        "A02": [
            ("Destinatario", case.supplier_repartition("A02")),
            (
                "Trabajo solicitado",
                "Paso propuesto al cliente del 26 al 30/10/2026, no iniciado y sin esperar al presupuesto: informática debe confirmar si la habilitación que muestra la exportación de cuentas corresponde a una ventana autorizada y pedir los registros conservados de VPN, puesto de salto y cuenta local de todo el periodo disponible, como mínimo desde la última ventana autorizada, contrastando cada sesión con su ticket y ventana para comprobar uso fuera de ventana sin presumir intrusión. Ante uso no autorizado, aplicar el procedimiento de incidentes de la empresa, fuera del diagnóstico. Al proveedor se solicita acordar de inmediato la alternativa de soporte para aplicar el procedimiento por ticket y ventana si procede. Cada proveedor cotiza sólo su parte: el proveedor informático cubre identidades remotas y puesto de salto; el mantenedor CNC confirma identidad técnica, necesidad y compatibilidad del acceso a máquina. No se duplica la conservación de configuración solicitada en A01. Conciliar técnico, identidad VPN, puesto de salto, acceso a ingeniería y cuenta local; documentar autorización, ventana y registro de cierre. Separar este paso inmediato del resto de cambios presupuestados.",
            ),
            (
                "Punto de partida disponible",
                "El procedimiento PR-SOP-02 exige aprobación de mantenimiento, identidad nominativa, ventana y registro de cierre. La exportación ficticia muestra una cuenta genérica habilitada. No documenta la fecha de caducidad. No se aportan registros que vinculen esa identidad con VPN ni demuestren exposición, sesiones o MFA. El cliente facilitará procedimiento y extractos autorizados sin credenciales. Se requiere aclarar la discrepancia, no presumir una intrusión.",
            ),
            (
                "Resultado solicitado",
                "Propuesta de configuración y procedimiento compatibles con el fabricante, o excepción motivada para aprobación. Identificar permisos, ventana, alternativa de soporte y evidencias de habilitación y cierre. La eficacia sólo podrá revisarse con registros posteriores autorizados.",
            ),
        ],
        "A04": [
            ("Destinatario", case.supplier_repartition("A04")),
            (
                "Trabajo solicitado",
                "Presupuestar primero la definición de una prueba de recuperación aislada o en entorno aprobado por fabricante. Identificar servicio a recuperar, paquete de partida, licencias, recursos, entorno, pasos, autorizaciones, criterios de éxito y parada, conservación de evidencias y vuelta al estado anterior. Cotizar ejecución como fase separada, sin autorización implícita.",
            ),
            (
                "Punto de partida y pendientes",
                "Célula de seis activos: CNC, operación, ingeniería CAM, almacén de copias, acceso de soporte y conmutador. Producción propone recuperar el servicio de preparación del siguiente trabajo en ocho horas y tolerar como máximo la pérdida de trabajo de un cambio de turno. Ambos objetivos están pendientes de aprobación y medición. Catálogo y paquetes aún deben validarse con sus proveedores. Calidad exige revisión aprobada y primera pieza antes de liberar producción.",
            ),
            (
                "Resultado solicitado",
                "Especificación y presupuesto por fases con alcance, dependencias y exclusiones. Un acta posterior deberá registrar entorno, pasos, resultados, incidencias y tiempos medidos frente a criterios aprobados y validación técnica y de producción. Un ensayo fallido no acredita recuperación; aceptar la especificación no acredita haber ejecutado la prueba.",
            ),
        ],
    }


def offline_styles(assets):
    """The extracted report has its own assets directory, independent of the web root."""
    css = (assets / "site.css").read_bytes().replace(b"/assets/fonts/", b"fonts/")
    yield "site.css", css
    for name in ("fonts/Barlow-Regular.ttf", "fonts/Barlow-SemiBold.ttf", "fonts/OFL.txt"):
        yield name, (assets / name).read_bytes()
