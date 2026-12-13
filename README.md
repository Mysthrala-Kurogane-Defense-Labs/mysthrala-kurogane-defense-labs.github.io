# Web corporativa de MKDL

Sitio estático de servicio y contacto para Mysthrala Kurogane Defense Labs. La portada se dirige a talleres que necesitan responder a una petición de evidencias de ciberseguridad de un comprador.

La revisión documental entrega una respuesta editable y un informe breve con evidencias, carencias y próximos pasos. [Condiciones](detalle-servicio.html) reúne la cobertura, el precio de partida y los plazos, y [OT Check](ot-check.html) describe la revisión de un proceso industrial. El alcance y el precio final se fijan en el presupuesto.

Kalista realiza personalmente el servicio. Kurogane Hub tiene su propio repositorio.

## Editar y comprobar

La web no requiere JavaScript, instalación de paquetes ni servicios externos. Usa la marca y el logotipo originales. Antes de preparar publicación deben pasar ambos empaquetados:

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

## Muestras de entrega sintéticas

[`muestra-respuesta.html`](muestra-respuesta.html) presenta la muestra breve de la portada, con versiones descargables y ejemplos editables de presupuesto y contrato. El informe OT Check anterior y sus descargas conservan sus URL.

`scripts/ot_check_case.py` contiene los datos de un ejercicio enteramente ficticio: seis activos, catálogo de recuperación por activo y 26 objetos trazables, quince fichas, cinco comprobaciones y cuatro acciones ordenadas. No acredita visita, cliente, seguimiento ni recuperación real. No es un procedimiento de intervención en un control CNC.

`scripts/render_complete_sample.py`, invocado mediante `scripts/build-sample.py`, genera HTML legible, informe PDF, resumen de dos páginas para gerencia, tres pliegos separados, ocho CSV editables y ZIP sin conexión. A01 se comparte mediante assets/MKDL_Encargo_A01.zip, que reúne el PDF y MKDL_Catalogo_Proveedor.csv sin referencias internas del informe. No remitir el PDF suelto. MKDL_Catalogo_Recuperacion.csv conserva la trazabilidad interna y campos vacíos para paquete, revisión y procedimiento confirmados. La asignación única por objeto gobierna el reparto entre A01, A02 y A04. Los archivos de texto de las muestras son no ejecutables. Las cinco fuentes antiguas se conservan en Git como antecedente sintético, excluidas de los dos exports públicos. El CSV de catálogo tiene una fila por objeto, estado de cobertura, proveedor competente y campos de cierre; no se marca cerrado por incluirlo en la lista. Los pliegos son solicitudes autónomas para los proveedores de cada parte del proceso. A01 debe acompañarse del catálogo para proveedor, incluido en el ZIP específico, como indica su segunda página.

La generación requiere Python3.11 o superior y las dependencias de autoría `reportlab`, `pypdf` y `pypdfium2`. No son dependencias de ejecución del sitio ni del empaquetado para publicar. Usar un entorno de autoría que ya las tenga o uno aislado aprobado:

```powershell
py -3 scripts/build-sample.py
```

El generador conserva salida determinista. No editar los derivados como una segunda fuente. El PNG de vista previa se obtiene automáticamente de la primera página del PDF vigente. Los CSV usan UTF-8 con BOM y punto y coma. `assets/mkdl-logo-print.png` deriva del SVG original.

## Archivos y límites

- `index.html`, `index.md` y `llms.txt`: explicación y descubrimiento de la oferta.
- `muestra-respuesta.html` y `assets/ejemplo-*`: muestra breve y descargas.
- `muestra-ot-check.html` y `assets/MKDL_*`: ejercicio anterior, documentos y tablas.
- `assets/site.css` y `assets/mkdl-logo.svg`: identidad original conservada.
- `assets/ot-check.css`, `assets/sample.css`, `assets/commercial.css`: ajustes de portada, informe y lectura de avisos.
- Avisos legales, privacidad, cookies y accesibilidad: textos que requieren revisión contra actividad y proveedores reales antes de publicar.
- `.well-known/security.txt` y `security.txt`: contacto y vigencia idénticos.
- `CNAME`, metadatos, `sitemap.xml` y `robots.txt`: dominio previsto mkdl.jp.

La ausencia de formularios, analítica o almacenamiento programado en las fuentes no acredita la configuración del alojamiento, CDN o correo. La identidad jurídica necesaria no se sustituye por el nombre profesional ni se rellena por inferencia. No introducir expedientes, radar, datos económicos personales, secretos ni documentos de cliente en este repositorio público.

El workflow valida los paquetes en cada pull request. GitHub Pages publica desde `main`. El paquete para Cloudflare se describe en [su guía](cloudflare/README.md).

Usar exclusivamente información sintética en incidencias. Documentación y contenido visual conservan los términos de [LICENSE](LICENSE).


## Catálogo bilingüe / Katalogo elebiduna

La fuente común está en el repositorio mysthrala-kurogane-defense-labs.github.io, en scripts/catalog. Edita prices.json, es.json, eu.json y las plantillas. Desde ese repositorio, con ambos checkouts actualizados, ejecuta `python3 scripts/catalog/build.py . ../mkdl-eus` (Python 3.11+, WeasyPrint 70.0 y DejaVu Sans para generar los PDF). Revisa las dos salidas y publica ambos cambios juntos. Cada repositorio valida su manifiesto en el empaquetado. Las páginas estáticas se sirven sin dependencias.
