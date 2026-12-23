# MKDL · Ciberseguridad industrial en Elgoibar

La web explica tres encargos para talleres y empresas de software. La revisión documental prepara una respuesta para el comprador. El Diagnóstico de Ciberseguridad Industrial organiza un plan de mantenimiento. Las pruebas de software documentan una versión y los criterios de aceptación. Se aceptan consultas y solicitudes de presupuesto. Cada encargo se confirma por escrito según el alcance, la disponibilidad y la cobertura profesional.

## Edición de las dos webs

El repositorio `Mysthrala-Kurogane-Defense-Labs/mysthrala-kurogane-defense-labs.github.io` contiene las fuentes de los dos sitios en `scripts/catalog/`. En el repositorio de mkdl.eus se guardan las salidas en euskera. Edita las plantillas, los fragmentos de `es/` y `eu/`, `style.css`, `prices.json` y los contenidos de cada idioma en `es.json` y `eu.json`. En esos dos últimos archivos, `status` alimenta el aviso, privacidad, contacto, las fichas y los catálogos. Las cifras del caso ficticio EJ-RD-001 corresponden a su propio presupuesto.

Para regenerar desde el repositorio de mkdl.jp, indica la ruta al segundo checkout. Usa Python 3.11 o posterior, un entorno aislado y las bibliotecas nativas de WeasyPrint, incluido Pango. En Windows, si hace falta, define `WEASYPRINT_DLL_DIRECTORIES` con la carpeta de las DLL.

```powershell
py -3 -m venv ../mkdl-author
../mkdl-author/Scripts/python.exe -m pip install -r scripts/catalog/requirements.txt
../mkdl-author/Scripts/python.exe scripts/catalog/build.py . ../mkdl-eus
```

El generador produce 18 páginas por idioma más una por artículo, incluido el 404, el CSS compartido, 6 imágenes sociales por idioma, un catálogo PDF de 4 páginas por idioma, el sitemap, Markdown y los manifiestos SHA-256. Los PDF y las tarjetas usan Barlow local. La cabecera y el pie enlazan al inicio con el mismo logotipo corto, `assets/mkdl-siglas.svg`. El generador `identity.py` reutiliza el símbolo y los contornos de las cuatro letras de `assets/mkdl-logo.svg`. Todas las muestras, el informe completo del diagnóstico y sus anexos se generan en castellano y euskera. Las URL históricas de mkdl.eus entregan la edición en euskera.

## Comprobar cada repositorio

El sitio público es estático y funciona sin JavaScript. El empaquetado usa la biblioteca estándar de Python. Ejecuta los dos destinos en cada repositorio.

```powershell
py -3 scripts/package-site.py --target github
py -3 scripts/package-site.py --target cloudflare
```

Se exportan únicamente archivos públicos a `_site` y `_site-cloudflare`. Cada operación recrea sólo su directorio fijo, validando enlaces y fragmentos locales. No publicar la raíz completa del repositorio.

Vista local del exportado:

```powershell
py -3 -m http.server 4174 --bind 127.0.0.1 --directory _site
```

Abrir `http://127.0.0.1:4174/` y cerrar el servidor con Ctrl+C. Comprobar escritorio, móvil, teclado, enlaces, descargas, legibilidad y avisos legales. En Linux, sustituir `py -3` por `python3`.


Comprueba conjuntamente los dos paquetes desde el repositorio de mkdl.jp después de generarlos.

```powershell
py -3 scripts/check-pair.py . ../mkdl-eus
```

La prueba recorre los enlaces entre ambos dominios, el cambio de idioma en ambos sentidos, los importes y las imágenes sociales. Revisa también cada página en móvil, el foco por teclado y los enlaces de los catálogos. Comprueba los avisos con la titular antes de la publicación y verifica en el alojamiento real el correo, el primer foco y las directivas de rastreo. El empaquetado local no reproduce las transformaciones del CDN.

## Muestras de entrega por servicio

Cada edición ofrece tres paquetes locales en `assets/MKDL-{RD,OT,SW}-{ES,EU}.zip`. Las fichas enlazan con `#descargas` en la página de cada caso. El generador de mkdl.jp usa `scripts/catalog/samples.py`, las dos fuentes `samples-es.json` y `samples-eu.json` y las plantillas de informe y descarga. Las fuentes y sus salidas se validan con el manifiesto. Regenera con el mismo comando del catálogo.

- La descarga y el índice de RD enlazan el ZIP del otro idioma. RD incluye el informe interno, el borrador para el comprador en Word y texto y su registro CSV. La carpeta A04 contiene la solicitud en TXT para el mantenedor. Comprueba que coincide con la de OT y que el índice identifica a quién va dirigida. La carpeta 03 contiene la hoja de autorización y cierre en DOCX y TXT, el presupuesto y el contrato ficticios. Sus copias coinciden con las descargas individuales de cada idioma. Los genera `purchase.py` desde `purchase-es.json` y `purchase-eu.json`. Compara las ocho cláusulas, fechas, permisos e importes en ambas versiones. Rellena los 18 campos de una copia local de la hoja de Word con datos ficticios y comprueba que se conservan al reabrirla. Registra la decisión sobre el original en el apartado 1 y la del extracto en el 2. Incluye la comprobación de las huellas PGP, la prueba de correo cifrado, el adjunto y la decisión final de gerencia.
- RD y OT guardan en la carpeta interna la ficha DEC para socios, con diez campos en Word y su copia en texto. Registra la respuesta del comprador sobre el acta concreta. En RD, la ficha PLAN de la carpeta 03 permite comprobar el plazo, las evidencias pendientes y los costes. Verifica sus diez campos y confirma que la consulta del último original y la recepción de los extractos necesarios y autorizados quedan diferenciadas. RD añade el cuestionario EJ-AC-001. Comprueba que P-02 sigue pendiente. La carpeta 00 del ZIP de RD separa la ficha de homologación real, generada con los datos del aviso legal. En el cuestionario CO-001 de la carpeta 03, las cinco ejecuciones no demuestran recuperación ni duración. Las tres filas deben conservar la referencia CONT-01 del comprador. Comprueba que se asigna al firmar quién pedirá el justificante de borrado y que el presupuesto no autoriza la salida del extracto.
- Desde el diagnóstico ampliado, abre la semana 10 y comprueba que solo la fila aceptada identifica el acta ACT-MEC-017. En SW, contrasta los informes ejecutivo (DIR) y técnico (TEC) de la versión 3.2 con el registro y la adenda de la 3.2.1. Si no hay hallazgos, revisa las condiciones de entrega de los dos informes en la tarifa.
- OT incluye un resumen y un plan de cuatro acciones. Las carpetas `Anexos-ES` en castellano y `Eranskinak-EU` en euskera contienen el informe largo, las matrices, las fichas y los tres pliegos. En Pliegos o Baldintza-agiriak, verifica los diez campos de cada pliego editable A01 y A02 en Word y su copia en texto. E11 no documenta caducidad. La carpeta A04 contiene una solicitud en Word con 13 campos y el mismo modelo en texto. El último campo permite indicar un límite conjunto sin IVA. Revisa también ambas copias del expediente sin conexión. El escenario trimestral incluye una columna vacía para la fecha de revisión acordada y va en `Seguimiento` o `Jarraipena`. La plantilla en blanco usa una fila por acción, proceso y proveedor. Desglosa las entregas por activo e ID de objeto para poder cerrar cada copia por separado. Distingue la evidencia exigida para cerrar cada fila de la que has recibido. El CSV independiente de la semana 10 del diagnóstico ampliado muestra dos filas de A01. Solo se cierra la que tiene evidencia de conservación. A04 pide el precio de cada fase y las fechas del plan, del ensayo y del acta firmada. Distingue la fecha de revisión de la próxima comprobación interna, que solo se programa para la fila pendiente. El estado de OR24 corresponde a la conciliación de accesos de A02. El alcance de A04 se aprueba para solicitar la oferta. Tras recibirla, la preparación y la ejecución requieren autorizaciones independientes. Envía juntos los dos archivos de la subcarpeta A01, sin el informe interno.
- SW incluye el informe inicial y un registro de dos hallazgos. La adenda V1 ilustra una verificación opcional posterior. Los estados de esa ronda no sustituyen a los de la entrega inicial. La carpeta 03 reúne el caso independiente de dos módulos EJ-SW-002, su registro CSV y su propia adenda 002-V1 para C-02. El CSV distingue aportación, cotejo interno, verificación de MKDL, firma de la adenda, responsable y fecha objetivo de corrección y decisión de envío del fabricante. Comprueba que C-01 no necesita corrección y que el 11 de diciembre en C-02 es un objetivo. La carpeta 04 contiene únicamente el modelo EXT para el comprador. Comprueba que EXT y la adenda identifican tanto la ficha L-17-V1 como el PDF X-17-V1 al verificar C-02. El caso ficticio EJ-SW-003 de la carpeta 05 ilustra una prueba distinta con dos centros, su impacto y la revisión de S-02 en la versión 4.1.1.

El desglose semanal se genera desde `weekly-es.json` y `weekly-eu.json`, con precios del catálogo. `annex-es.json` y `annex-eu.json` contienen los ejemplos adicionales. Coteja `supplier-eu.csv` y `tracking-eu.csv` al cambiar los originales de OT. La validación comprueba los códigos y fechas, no la equivalencia lingüística.

Al regenerar, revisa todas las páginas de los PDF, abre los borradores, presupuestos y contratos en Word y contrasta las descargas con los ZIP. La comprobación de pareja valida las copias incluidas, las filas de los registros y las referencias de las acciones OT. Los ejemplos no acreditan un encargo real.

## Informe extenso del diagnóstico

El repositorio de mkdl.jp es la fuente común del informe extenso y de los adjuntos técnicos en ambos idiomas. Si cambian sus datos, trabaja en la raíz de mkdl.jp. No regeneres adjuntos por separado en mkdl.eus. Los resúmenes en castellano y euskera son textos editados y requieren revisión cuando se actualiza el caso.

[`muestra-respuesta.html`](muestra-respuesta.html) presenta la muestra breve de la portada, con versiones descargables y ejemplos editables de presupuesto y contrato. El informe anterior del diagnóstico y sus descargas conservan sus URL.

`scripts/ot_check_case.py` contiene los datos de un ejercicio enteramente ficticio: seis activos, catálogo de recuperación por activo y 26 objetos trazables, quince fichas, cinco comprobaciones y cuatro acciones ordenadas. No acredita visita, cliente, seguimiento ni recuperación real. No es un procedimiento de intervención en un control CNC.

`scripts/render_complete_sample.py` genera el original en castellano. `scripts/catalog/ot_content.py` define las secciones y los encargos para ambas ediciones. `ot_eu.py` aplica las traducciones de `ot-eu.json` y construye el informe en HTML y PDF, el resumen, las ocho tablas, los pliegos, las vistas previas y el paquete sin conexión. Si cambia un texto del caso, comprueba los datos, traduce la nueva clave y retira la anterior. Las cinco fuentes antiguas quedan fuera del sitio público.

Para pedir presupuesto comparte `MKDL_Encargo_A01.zip` en castellano o `MKDL-A01-EU.zip` en euskera. El catálogo del proveedor omite las referencias internas. El catálogo de recuperación mantiene la trazabilidad y los campos de cierre por objeto. OR24 corresponde a A02. El A04 separa la preparación de la prueba de su ejecución.

La generación del informe extenso requiere Python 3.11 o posterior y `WeasyPrint`, `pypdfium2` y `Pillow` en el mismo entorno que las dependencias del catálogo. No son dependencias de ejecución del sitio ni del empaquetado para publicar. Usar un entorno de autoría que ya las tenga o uno aislado aprobado:

```powershell
../mkdl-author/Scripts/python.exe scripts/build-sample.py
```

Antes de regenerar ambos sitios, coteja el apartado `report` de `scripts/catalog/samples-es.json` y `samples-eu.json` con el caso y los anexos regenerados. Actualiza en ambos idiomas las fechas y revisiones, las cinco comprobaciones, sus fuentes, las acciones, los plazos, los responsables y los criterios de cierre. Comprueba también los extractos de las páginas web. El generador verifica una huella conjunta de `scripts/ot_check_case.py`, el fragmento HTML y los ocho CSV. Si cambia, se detiene antes de escribir en los sitios y muestra la nueva huella. Regístrala en `reviewed_ot_sha256` de ambos idiomas solo después de reconciliar el contenido. Vuelve a ejecutar el generador y las comprobaciones de ambos destinos.

```powershell
../mkdl-author/Scripts/python.exe scripts/catalog/build.py . ../mkdl-eus
```

Ejecuta ambos pasos al modificar `scripts/catalog/annex.css`, `scripts/render_complete_sample.py` o las plantillas A01, A02 o A04 en `purchase.py` o `purchase-es.json`. El primer paso genera el fragmento `scripts/catalog/ot-report.html` y el paquete sin conexión en castellano con A04 en DOCX y TXT. El segundo integra el fragmento en mkdl.jp y genera el equivalente en euskera para mkdl.eus. Comprueba con `scripts/check-pair.py` que cada copia de la plantilla coincide con la descarga directa. El PNG de vista previa se obtiene automáticamente de la primera página del PDF vigente. Los CSV usan UTF-8 con BOM y punto y coma. `assets/mkdl-logo-print.png` deriva del SVG original.

## Archivos y límites

- `index.html`, `index.md` y `llms.txt`: explicación y descubrimiento de la oferta.
- `muestra-respuesta.html` y `assets/ejemplo-*`: muestra breve y descargas.
- `muestra-ot-check.html` y `assets/MKDL_*`: ejercicio anterior, documentos y tablas.
- `assets/catalog.css`, `assets/mkdl-siglas.svg` y `assets/mkdl-logo.svg` definen la presentación y la marca.
- `muestra-software.html` presenta la decisión inicial, el registro y la verificación opcional de dos hallazgos ficticios.
- Avisos legales, privacidad, cookies y accesibilidad: textos que requieren revisión contra actividad y proveedores reales antes de publicar.
- `.well-known/security.txt` y `security.txt`: contacto y vigencia idénticos.
- `CNAME`, metadatos, `sitemap.xml` y `robots.txt`: dominio previsto mkdl.jp.

La ausencia de formularios, analítica o almacenamiento programado en las fuentes no acredita la configuración del alojamiento, CDN o correo. La identidad jurídica necesaria no se sustituye por el nombre profesional ni se rellena por inferencia. No introducir expedientes, radar, datos económicos personales, secretos ni documentos de cliente en este repositorio público.

El workflow valida los paquetes en cada pull request. GitHub Pages publica desde `main`. El paquete para Cloudflare se describe en [su guía](cloudflare/README.md).

Usar exclusivamente información sintética en incidencias. Documentación y contenido visual conservan los términos de [LICENSE](LICENSE).

## Blog bilingüe

En el repositorio de mkdl.jp, añade cada artículo aprobado a la lista de `scripts/catalog/blog.json`. El generador publica todas las entradas de la lista, incluso si tienen fecha futura. Guarda los borradores fuera de ella. El ejemplo siguiente muestra una entrada individual.

```json
{
  "slug": "copias-ot",
  "date": "2026-12-16",
  "es": {
    "title": "¿Cuándo probaste la última copia?",
    "summary": "Qué comprobar antes de dar por buena una copia de seguridad.",
    "sections": [{"heading": "La prueba de restauración", "text": "Texto del artículo."}]
  },
  "eu": {
    "title": "Noiz probatu zenuen azken segurtasun-kopia?",
    "summary": "Zer egiaztatu segurtasun-kopia ontzat eman aurretik.",
    "sections": [{"heading": "Leheneratze-proba", "text": "Artikuluaren testua."}]
  },
  "social": {}
}
```

Conserva el mismo `slug` al actualizar el texto. Cada dominio sirve su traducción en `/blog-copias-ot.html`. Añade secciones a `sections` y separa los párrafos con `\n\n`. En `social` puedes añadir las claves `LinkedIn` y `X` con las URL HTTPS de los posts originales. El sitio muestra enlaces sin incrustar las redes sociales.

Para citar una fuente, añade el objeto `source` con la dirección HTTPS en `url` y el texto del enlace en `es` y `eu`. El enlace aparece al final del artículo en los dos idiomas.

Regenera las dos webs con el comando anterior y valida ambos destinos en cada repositorio. Revisa el índice por fecha, los enlaces y el cambio de idioma antes de publicar las dos versiones juntas.
