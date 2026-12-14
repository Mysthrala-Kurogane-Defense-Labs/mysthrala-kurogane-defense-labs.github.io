# MKDL · Ciberseguridad industrial en Elgoibar

La web explica tres encargos para talleres y empresas de software. La revisión documental prepara una respuesta para el comprador. OT Check organiza un plan de mantenimiento. Las pruebas de software documentan una versión y los criterios de aceptación. Se aceptan consultas y solicitudes de presupuesto. Cada encargo se confirma por escrito según el alcance, la disponibilidad y la cobertura profesional.

## Edición de las dos webs

El repositorio `Mysthrala-Kurogane-Defense-Labs/mysthrala-kurogane-defense-labs.github.io` contiene las fuentes de los dos sitios en `scripts/catalog/`. En el repositorio de mkdl.eus se guardan las salidas en euskera. Edita las plantillas, los fragmentos de `es/` y `eu/`, `style.css`, `prices.json` y los contenidos de cada idioma en `es.json` y `eu.json`. En esos dos últimos archivos, `status` alimenta el aviso, privacidad, contacto, las fichas y los catálogos. Las cifras del caso ficticio EJ-RD-001 corresponden a su propio presupuesto.

Para regenerar desde el repositorio de mkdl.jp, indica la ruta al segundo checkout. Usa Python 3.11 o posterior, un entorno aislado y las bibliotecas nativas de WeasyPrint, incluido Pango. En Windows, si hace falta, define `WEASYPRINT_DLL_DIRECTORIES` con la carpeta de las DLL.

```powershell
py -3 -m venv ../mkdl-author
../mkdl-author/Scripts/python.exe -m pip install -r scripts/catalog/requirements.txt
../mkdl-author/Scripts/python.exe scripts/catalog/build.py . ../mkdl-eus
```

El generador produce 17 páginas por idioma, incluido el 404, el CSS compartido, 6 imágenes sociales por idioma, un catálogo PDF de 4 páginas por idioma, el sitemap, Markdown y los manifiestos SHA-256. Los PDF y las tarjetas usan Barlow local. El logotipo provisional de cabecera reutiliza el símbolo y los contornos de las cuatro letras de `assets/mkdl-logo.svg`. Para sustituirlo por el oficial, actualiza `identity.py` y la proporción de la imagen en `layout.html`. Conserva la marca completa en el pie. Los adjuntos técnicos de ejemplo y el informe OT extenso siguen en castellano.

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

## Muestras de entrega sintéticas

[`muestra-respuesta.html`](muestra-respuesta.html) presenta la muestra breve de la portada, con versiones descargables y ejemplos editables de presupuesto y contrato. El informe OT Check anterior y sus descargas conservan sus URL.

`scripts/ot_check_case.py` contiene los datos de un ejercicio enteramente ficticio: seis activos, catálogo de recuperación por activo y 26 objetos trazables, quince fichas, cinco comprobaciones y cuatro acciones ordenadas. No acredita visita, cliente, seguimiento ni recuperación real. No es un procedimiento de intervención en un control CNC.

`scripts/render_complete_sample.py`, invocado mediante `scripts/build-sample.py`, genera el contenido de la muestra sin conexión, informe PDF, resumen de dos páginas para gerencia, tres pliegos separados, ocho CSV editables y ZIP sin conexión. A01 se comparte mediante assets/MKDL_Encargo_A01.zip, que reúne el PDF y MKDL_Catalogo_Proveedor.csv sin referencias internas del informe. No remitir el PDF suelto. MKDL_Catalogo_Recuperacion.csv conserva la trazabilidad interna y campos vacíos para paquete, revisión y procedimiento confirmados. La asignación única por objeto gobierna el reparto entre A01, A02 y A04. Los archivos de texto de las muestras son no ejecutables. Las cinco fuentes antiguas se conservan en Git como antecedente sintético, excluidas de los dos exports públicos. El CSV de catálogo tiene una fila por objeto, estado de cobertura, proveedor competente y campos de cierre; no se marca cerrado por incluirlo en la lista. Los pliegos son solicitudes autónomas para los proveedores de cada parte del proceso. A01 debe acompañarse del catálogo para proveedor, incluido en el ZIP específico, como indica su segunda página.

La generación requiere Python3.11 o superior y las dependencias de autoría `reportlab`, `pypdf`, `pypdfium2` y `Pillow`. No son dependencias de ejecución del sitio ni del empaquetado para publicar. Usar un entorno de autoría que ya las tenga o uno aislado aprobado:

```powershell
py -3 scripts/build-sample.py
```

Tras regenerar la muestra se debe ejecutar de nuevo el generador bilingüe. El fragmento de origen es `scripts/catalog/ot-report.html`. No editar los derivados como una segunda fuente. El PNG de vista previa se obtiene automáticamente de la primera página del PDF vigente. Los CSV usan UTF-8 con BOM y punto y coma. `assets/mkdl-logo-print.png` deriva del SVG original.

## Archivos y límites

- `index.html`, `index.md` y `llms.txt`: explicación y descubrimiento de la oferta.
- `muestra-respuesta.html` y `assets/ejemplo-*`: muestra breve y descargas.
- `muestra-ot-check.html` y `assets/MKDL_*`: ejercicio anterior, documentos y tablas.
- `assets/catalog.css`, `assets/mkdl-siglas.svg` y `assets/mkdl-logo.svg` definen la presentación y la marca.
- `muestra-software.html` ilustra una decisión de aceptación ficticia.
- Avisos legales, privacidad, cookies y accesibilidad: textos que requieren revisión contra actividad y proveedores reales antes de publicar.
- `.well-known/security.txt` y `security.txt`: contacto y vigencia idénticos.
- `CNAME`, metadatos, `sitemap.xml` y `robots.txt`: dominio previsto mkdl.jp.

La ausencia de formularios, analítica o almacenamiento programado en las fuentes no acredita la configuración del alojamiento, CDN o correo. La identidad jurídica necesaria no se sustituye por el nombre profesional ni se rellena por inferencia. No introducir expedientes, radar, datos económicos personales, secretos ni documentos de cliente en este repositorio público.

El workflow valida los paquetes en cada pull request. GitHub Pages publica desde `main`. El paquete para Cloudflare se describe en [su guía](cloudflare/README.md).

Usar exclusivamente información sintética en incidencias. Documentación y contenido visual conservan los términos de [LICENSE](LICENSE).
