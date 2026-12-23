"""Build all readable formats from the explicitly fictional ot_check_case fixture."""
from pathlib import Path
from html import escape as esc
from io import StringIO
import csv
import re
import zipfile
import ot_check_case as case

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
from catalog import ot_content, purchase

SERVICE = ot_content.service_name('es')
sections = ot_content.chapters(case)

def text_values():
 yield from [case.VERSION,case.NOTICE,case.TITLE]
 for s in sections:
  yield s['title']
  for b in s['blocks']:
   if b['type'] in ['p','h3']:yield b['text']
   elif b['type']=='dl':
    for k,v in b['items']:yield k;yield v
   elif b['type']=='table':
    yield from b['headers']
    for row in b['rows']:yield from row
   elif b['type']=='list':yield from b['items']
def block_html(b):
 t=b['type']
 if t=='p':return '<p>'+esc(b['text'])+'</p>'
 if t=='h3':return '<h3'+(f' id="{b["id"]}"' if b.get('id') else '')+'>'+esc(b['text'])+'</h3>'
 if t=='dl':return '<dl>'+''.join(f'<dt>{esc(k)}</dt><dd>{esc(v)}</dd>' for k,v in b['items'])+'</dl>'
 if t=='list':return '<ul>'+''.join('<li>'+esc(v)+'</li>' for v in b['items'])+'</ul>'
 if t=='sources':return '<p class="sample-source">Fuentes: '+', '.join(f'<a href="#evidencia-{e.lower()}">{esc(case.evidence_by_id[e]["title"])} ({e})</a>' for e in b['ids'])+'.</p>'
 if t=='related':return '<p class="sample-source">Volver al plan: '+', '.join('<a href="#accion-'+aid.lower()+'">'+aid+'</a>' for aid in b['ids'])+'.</p>'
 if t=='table':return '<div class="sample-table" role="region" tabindex="0" aria-label="Tabla: '+esc(b['headers'][0],quote=True)+'"><table role="table"><thead role="rowgroup"><tr role="row">'+''.join('<th scope="col" role="columnheader">'+esc(v)+'</th>' for v in b['headers'])+'</tr></thead><tbody role="rowgroup">'+''.join('<tr role="row">'+''.join('<td role="cell"><span class="cell-label" aria-hidden="true">'+esc(label)+'</span>'+esc(v)+'</td>' for label,v in zip(b['headers'],row))+'</tr>' for row in b['rows'])+'</tbody></table></div>'
 raise ValueError(t)

head=f'''<!doctype html><html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><title>Informe completo de ejemplo · {esc(SERVICE)} | MKDL</title><meta name="description" content="Caso ficticio completo: decisión para gerencia, proceso, activos, comprobaciones, encargos a proveedores y evidencias legibles."/><meta name="theme-color" content="#ecebea"/><meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self'; img-src 'self' data:; script-src 'none'; connect-src 'self'; base-uri 'self'; form-action 'none';"/><link rel="canonical" href="https://mkdl.jp/muestra-ot-check.html"/><link rel="icon" href="assets/mkdl-icon.svg" type="image/svg+xml"/><link rel="stylesheet" href="assets/site.css?v=20261030-legal-mobile"/><link rel="stylesheet" href="assets/sample.css?v=20261026-lectura"/></head><body><a class="skip-link" href="#contenido">Saltar al contenido</a>'''
header=f'''<header class="site-header"><a class="brand" href="index.html" aria-label="MKDL, inicio"><img src="assets/mkdl-logo.svg" alt="Mysthrala Kurogane Defense Labs" width="970" height="214"/></a><nav aria-label="Navegación principal"><a href="index.html#servicio">{esc(SERVICE)}</a><a class="nav-contact" href="index.html#contacto">Contacto</a></nav></header>'''
footer='''<footer><div class="footer-brand"><img src="assets/mkdl-logo.svg" alt="" width="970" height="214"/></div><nav class="footer-links" aria-label="Información legal"><a href="aviso-legal.html">Aviso legal</a><a href="privacidad.html">Privacidad</a><a href="cookies.html">Cookies</a><a href="accesibilidad.html">Accesibilidad</a><a href="security-policy.html">Seguridad</a></nav><p class="copyright">© 2026 Mysthrala Kurogane Defense Labs</p></footer></body></html>'''
main='<main id="contenido" tabindex="-1" class="sample-report"><h1>'+esc(case.TITLE)+'</h1><p>'+esc(case.VERSION)+'</p><p class="sample-notice">'+esc(case.NOTICE)+'</p><p class="sample-downloads"><a href="assets/MKDL_Ejemplo_Informe_Gerencia.pdf" download>Descargar el informe completo en PDF</a><a href="assets/MKDL_Muestra_Sintetica.zip" download>Descargar la entrega para leer sin conexión</a></p>'
for s in sections:main+='<section aria-labelledby="'+s['id']+'"><h2 id="'+s['id']+'">'+esc(s['title'])+'</h2>'+''.join(block_html(b) for b in s['blocks'])+'</section>'
csv_labels={'MKDL_Matriz_Sintetica.csv':'Plan de actuaciones','MKDL_Inventario_Sintetico.csv':'Inventario y dependencias','MKDL_Comprobaciones_Sinteticas.csv':'Comprobaciones y límites','MKDL_Evidencias_Sinteticas.csv':'Registro de evidencias','MKDL_Encargos_Proveedor.csv':'Encargos a proveedores','MKDL_Catalogo_Recuperacion.csv':'Catálogo de recuperación','MKDL_Catalogo_Proveedor.csv':'Catálogo autónomo para proveedores'}
csv_labels['MKDL-Seguimiento-ES.csv']='Plantilla de seguimiento en blanco'
csv_labels['MKDL-A01-10S-ES.csv']='Diagnóstico ampliado · Otro ejemplo ficticio con dos proveedores en la semana 10'
csv_labels['MKDL_Revision_Trimestral.csv']='Ejemplo de revisión trimestral'
brief_names={a['id']:'MKDL_Pliego_'+a['id']+'.pdf' for a in case.actions if a['id'] in ['A01','A02','A04']}
main+='<p>Para compartir A01, descargar el <a href="assets/MKDL_Encargo_A01.zip" download>encargo A01 completo (ZIP con pliego y catálogo para proveedor)</a>. Para consultar los PDF: '+', '.join('<a href="assets/'+name+'" download>Pliego '+aid+' (PDF)</a>' for aid,name in brief_names.items())+'. A01 se comparte siempre junto con MKDL_Catalogo_Proveedor.csv, no como PDF suelto. A02 y A04 contienen su contexto y condiciones. No es necesario remitir el informe interno.</p>'
main+='<p><a href="assets/MKDL_Decisiones_y_Plan.pdf" download>Decisión y recursos para gerencia (dos páginas PDF)</a></p>'
main+='<p>Tablas editables para hoja de cálculo: '+', '.join('<a href="assets/'+name+'" download>'+label+' (CSV)</a>' for name,label in csv_labels.items())+'.</p></main>'
html=head+header+main+footer
assert not re.search('[\u2013\u2014]',html)
# The online report shares navigation and an executive summary with both sites.
# Run catalog/build.py after refreshing this fragment. Keep the offline ZIP standalone.
fragment = main.partition('>')[2].removesuffix('</main>')
(ROOT/'scripts/catalog/ot-report.html').write_text(fragment + '\n', encoding='utf-8', newline='\n')

# Preserve headings, tables, links and reading order in every exported PDF.
from weasyprint import HTML
import os

os.environ.setdefault('SOURCE_DATE_EPOCH', '1792969200')
css = (ROOT / 'scripts/catalog/annex.css').read_text('utf-8').replace('{service}', SERVICE)


def pdf(name, title, body, expected_pages):
    markup = ('<!doctype html><html lang="es"><meta charset="utf-8">'
              '<meta name="author" content="MKDL"><title>' + esc(title) + '</title>'
              '<style>' + css + '</style><body><header>'
              '<img src="assets/mkdl-logo.svg" alt="MKDL"></header>' + body + '</body></html>')
    doc = HTML(string=markup, base_url=ROOT.as_uri() + '/').render()
    if len(doc.pages) != expected_pages:
        pages = [list(page.anchors) for page in doc.pages]
        raise ValueError(f'{name} expected {expected_pages} pages, got {len(pages)}: {pages}')
    (ASSETS / name).write_bytes(doc.write_pdf(pdf_tags=True))


def report(chapters):
    return ('<h1>' + esc(case.TITLE) + '</h1><p class="notice">' + esc(case.VERSION)
            + '</p><p>' + esc(case.NOTICE) + '</p>' + ''.join(
                f'<h2 id="{s["id"]}">{esc(s["title"])}</h2>'
                + ''.join(block_html(b) for b in s['blocks']) for s in chapters))


pdf('MKDL_Ejemplo_Informe_Gerencia.pdf', SERVICE + ' · Caso ficticio completo', report(sections), 15)
pdf('MKDL_Decisiones_y_Plan.pdf', SERVICE + ' · Decisión y recursos', report(sections[:2]), 2)

# Supplier-facing requests stand alone; internal action tasks stay in the client matrix.
supplier_fields = ot_content.supplier_requests(case)
for a in case.actions:
 if a['id'] not in brief_names:continue
 fields=[('Contacto del cliente','[Persona de contacto designada por el cliente]'),*supplier_fields[a['id']],('Condiciones antes de intervenir',a['change_safety']),('Siguiente paso','Proponer alcance, coste, fecha, plazo, interfaces, autorizaciones y exclusiones. Este documento solicita presupuesto y no autoriza una intervención. La persona de contacto debe confirmar alcance y destinatarios antes de utilizarlo.')]
 parts = ['<main class="brief"><p>Petición de presupuesto · ' + a['id'] + '</p>',
          '<h1>' + esc(a['title']) + '</h1>',
          '<p class="notice">Ejercicio ficticio M-01. Sin cliente, instalación ni autorización reales.</p>']
 if a['id'] == 'A04':
  parts.append('<p><strong>Pide el precio de cada fase y las fechas de entrega del plan, realización de la prueba y entrega del acta firmada.</strong> Antes, acuerda con el comprador qué recuperar, '
               'en cuánto tiempo y qué acta aceptará. Aprueba el alcance para pedir oferta. Al recibirla, '
               'autoriza por separado la preparación y, si procede, la prueba.</p>')
 for label, text in fields:
  parts.append(f'<h2>{esc(label)}</h2><p>{esc(text)}</p>')
 if a['id'] == 'A01':
  parts.extend(['<h2 class="new-page">Cobertura y reparto por proveedor</h2>',
                '<p>Compartir este PDF junto con MKDL_Catalogo_Proveedor.csv, incluidos en MKDL_Encargo_A01.zip. '
                'Se cotizan aquí los objetos A01. OR24 se solicita solo en A02. Para AS05, A01 conserva la '
                'configuración de VPN y puesto de salto. A02 concilia identidades, ticket y autorización. '
                'Ninguna fila autoriza intervenir.</p>'])
  for code, content, status, owner, *_ in case.recovery:
   selected = [x for x in case.recovery_objects if x['asset'] == code and x['brief'] == 'A01']
   providers = ', '.join(dict.fromkeys(x['supplier'] for x in selected))
   if code == 'AS05':
    content = '; '.join(x['object'] for x in selected).rstrip('.') + '.'
    status = '; '.join(x['state'] for x in selected) + '. Identidad, ticket y autorización se solicitan solo en A02.'
   parts.append(f'<h2>{code} · {esc(owner)}</h2><p>{esc(content)} {esc(status)} '
                f'Proveedor a consultar: {esc(providers)}.</p>')
 parts.append('</main>')
 pdf(brief_names[a['id']], SERVICE + ' · Pliego ' + a['id'], ''.join(parts), 2 if a['id']=='A01' else 1)

import pypdfium2
from PIL import Image
preview=pypdfium2.PdfDocument(str(ASSETS/'MKDL_Decisiones_y_Plan.pdf'))
preview_image=preview[0].render(scale=1.8).to_pil().convert('RGB')
preview_image.save(ASSETS/'muestra-decision.png')
for width in [384,preview_image.width]:
 image=preview_image if width==preview_image.width else preview_image.resize((width,round(preview_image.height*width/preview_image.width)),Image.Resampling.LANCZOS)
 target=ASSETS/f'muestra-decision-{width}.webp'
 image.save(target,format='WEBP',lossless=True,method=6)
 with Image.open(target) as decoded:assert decoded.convert('RGB').tobytes()==image.tobytes()

def write_csv(name,headers,rows):
 b=StringIO(newline='');w=csv.writer(b,delimiter=';',lineterminator='\n');w.writerow(headers);w.writerows(rows);(ASSETS/name).write_text(b.getvalue(),encoding='utf-8-sig',newline='')
write_csv('MKDL_Matriz_Sintetica.csv',['Escenario','Orden','ID','Actuación','Prioridad','Motivo','Responsable de cierre propuesto','Participantes','Plazo o condición','Recursos estimados','Trabajo','Entradas','Dependencias','Condiciones previas','Aceptación','Evidencia de cierre','Cierre posterior de recuperación','Estado','Fuentes','Comprobaciones','Persona asignada','Fecha objetivo acordada','Fecha de cierre','Evidencia recibida','Próxima revisión'],[['FICTICIO',a['rank'],a['id'],a['title'],a['priority'],a['reason'],a['owner'],a['participants'],a['due'],a['resources'],a['task'],a['inputs'],a['dependency'],a['change_safety'],a['acceptance'],a['proof'],a.get('technical_success',''),a['status'],' '.join(a['sources']),' '.join(a['checks']),a['assigned_person'],a['target_date'],a['close_date'],a['received_evidence'],a['next_review']] for a in case.actions])
write_csv('MKDL_Inventario_Sintetico.csv',['ID','Activo','Función','Dependencias','Responsable del escenario','Límite'],case.assets)
write_csv('MKDL_Catalogo_Recuperacion.csv',['Escenario','ID objeto','Activo','Objeto','Aplicabilidad','Ubicación','Custodia propuesta','Estado de cobertura','Fuentes','Siguiente comprobación','Proveedor a consultar','Pliego correspondiente','Paquete identificado','Revisión confirmada','Procedimiento validado','Estado de cierre','Evidencia de cierre','Fecha de cierre'],[['FICTICIO']+[r[k] for k in ['id','asset','object','applicability','location','custodian','state','evidence','next','supplier','brief','package','revision','procedure','close_state','close_evidence','close_date']] for r in case.recovery_objects])
write_csv('MKDL_Catalogo_Proveedor.csv',['Escenario','ID objeto','Activo','Objeto','Aplicabilidad','Ubicación','Custodia propuesta','Estado de cobertura','Siguiente comprobación','Proveedor a consultar','Pliego correspondiente','Paquete identificado','Revisión confirmada','Procedimiento validado','Estado de cierre','Evidencia de cierre','Fecha de cierre'],[['FICTICIO']+[r[k] for k in ['id','asset','object','applicability','location','custodian','state','next','supplier','brief','package','revision','procedure','close_state','close_evidence','close_date']] for r in case.supplier_recovery])
write_csv('MKDL_Revision_Trimestral.csv',['Escenario','Acción','Cambio del escenario','Evidencia recibida','Siguiente decisión','Rol responsable propuesto','Persona asignada','Fecha objetivo ficticia','Estado','Fecha de cierre','Fecha de revisión acordada'],[['FICTICIO',*r,next(a['owner'].split(',')[0] for a in case.actions if a['id']==r[0]),'Designada por gerencia en el escenario ficticio (nombre omitido)','05/02/2027','Abierto: pendiente de evidencia de cierre','',''] for r in case.followup])
write_csv('MKDL_Comprobaciones_Sinteticas.csv',['ID','Comprobación','Estado','Método','Resultado','Límite','Fuentes'],[[c[k] for k in ['id','title','state','method','result','limit']]+[' '.join(c['sources'])] for c in case.checks])
write_csv('MKDL_Evidencias_Sinteticas.csv',['ID','Título','Procedencia','Fecha','Participante ficticio','Tipo','Contenido','Qué respalda','Límite'],[[e[k] for k in ['id','title','source','date','author','kind']]+[' | '.join(k+': '+v for k,v in e['fields']),e['supports'],e['limit']] for e in case.evidence])
write_csv('MKDL_Encargos_Proveedor.csv',['Escenario','ID','Encargo','Destinatario o reparto','Trabajo solicitado','Punto de partida','Resultado solicitado','Autorizaciones y seguridad','Estado'],[['FICTICIO',a['id'],a['title'],supplier_fields[a['id']][0][1],supplier_fields[a['id']][1][1],supplier_fields[a['id']][2][1],supplier_fields[a['id']][3][1],a['change_safety'],'Solicitud de presupuesto; no autoriza intervención'] for a in case.actions if a['id'] in ['A01','A02','A04']])
columns = ['Acción', 'Proceso', 'Proveedor', 'Persona asignada', 'Fecha objetivo',
           'Evidencia exigida para cerrar', 'Evidencia recibida',
           'Siguiente decisión', 'Estado', 'Fecha de cierre', 'Fecha de revisión acordada',
           'Activo', 'ID de objeto', 'Próxima comprobación interna']
write_csv('MKDL-Seguimiento-ES.csv', columns, [[''] * len(columns) for _ in case.actions])
write_csv('MKDL-A01-10S-ES.csv', columns, ot_content.industrial_followup('es'))
with zipfile.ZipFile(ASSETS/'MKDL_Encargo_A01.zip','w') as bundle:
 for name in ['MKDL_Pliego_A01.pdf','MKDL_Catalogo_Proveedor.csv']:
  info=zipfile.ZipInfo(name,date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;bundle.writestr(info,(ASSETS/name).read_bytes())
 info=zipfile.ZipInfo('LEEME.txt',date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
 bundle.writestr(info,'Encargo ficticio A01: leer MKDL_Pliego_A01.pdf junto con MKDL_Catalogo_Proveedor.csv. Cada proveedor cotiza sólo su competencia. La columna Pliego correspondiente separa los objetos A01 del objeto OR24, que se solicita sólo en A02. No se autoriza intervención ni se acredita restauración.\n')

offline_header=re.sub(r'<nav.*?</nav>','',header.replace('href="index.html"','href="#contenido"'),flags=re.S)
offline=head+offline_header+re.sub(r'<p class="sample-downloads">.*?</p>','',main,flags=re.S)+'<footer><p>MKDL | Ejemplo ficticio. Informe y evidencias incluidos.</p></footer></body></html>'
with zipfile.ZipFile(ASSETS/'MKDL_Muestra_Sintetica.zip','w') as z:
 def add_file(name,data):
  info=zipfile.ZipInfo(name,date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,data)
 terms,logo=purchase.materials(ROOT,'es')
 for code,key in [('A01','a01'),('A02','a02'),('A04','trial')]:
  word,plain=purchase.worksheet(terms,key,'es',logo)
  add_file(f'assets/MKDL-{code}-ES.docx',word)
  add_file(f'assets/MKDL-{code}-ES.txt',plain)
 forms='<p>A04 · Para pedir presupuesto al mantenedor, rellena el modelo en <a href="assets/MKDL-A04-ES.docx">Word (DOCX)</a> o <a href="assets/MKDL-A04-ES.txt">texto (TXT)</a>.</p>'
 forms+='<p>Adapta el pliego para pedir oferta. Adjunta el catálogo del proveedor con A01. <a href="assets/MKDL-A01-ES.docx">A01 · Copias (DOCX)</a> · <a href="assets/MKDL-A01-ES.txt">A01 (TXT)</a> · <a href="assets/MKDL-A02-ES.docx">A02 · Soporte (DOCX)</a> · <a href="assets/MKDL-A02-ES.txt">A02 (TXT)</a>.</p>'
 add_file('muestra-ot-check.html',offline.replace('</h1>','</h1>'+forms,1))
 add_file('LEEME.txt','MKDL · ' + SERVICE + ' · ejemplo ficticio\n\nAbre muestra-ot-check.html o assets/MKDL_Ejemplo_Informe_Gerencia.pdf. Incluyen decisiones, proceso, catálogo por activo, plan, seguimiento y quince fichas legibles. Las dos primeras páginas del PDF resumen la decisión y los recursos. No necesitan Internet.\n\nConserva assets junto al HTML. Las tablas CSV se importan con punto y coma y UTF-8. Para A01, comparte MKDL_Encargo_A01.zip: contiene MKDL_Pliego_A01.pdf junto con MKDL_Catalogo_Proveedor.csv. No envíes A01 como PDF suelto. A02 y A04 son pliegos autónomos. El catálogo interno conserva trazabilidad al informe; la copia de proveedor elimina referencias internas no necesarias para presupuestar.\n\nEn MKDL-Seguimiento-ES.csv usa una fila por acción, proceso y proveedor. Si hay varios objetos, abre una fila por objeto e indica el activo y el ID del catálogo. Así puedes aceptar OR08 y dejar OR09 pendiente para el mismo proveedor. Distingue la evidencia exigida para cerrar cada fila de la que has recibido. Anota la fecha de revisión acordada. Si queda algo pendiente, fija en la última columna cuándo lo comprobará el taller. Esa fecha es interna y no añade otra revisión de MKDL. MKDL-A01-10S-ES.csv muestra otro caso ficticio en la semana 10 del diagnóstico ampliado. Aceptar la copia de un proveedor deja pendiente la del otro.\n\nCaso inventado. No se ha realizado una visita, cambio, seguimiento o restauración real.\n')
 for name,data in ot_content.offline_styles(ASSETS):add_file('assets/'+name,data)
 for name in ['sample.css','mkdl-logo.svg','mkdl-icon.svg','MKDL_Ejemplo_Informe_Gerencia.pdf','MKDL_Decisiones_y_Plan.pdf',*brief_names.values(),*csv_labels,'MKDL_Encargo_A01.zip']:add_file('assets/'+name,(ASSETS/name).read_bytes())
print('Generado el ejemplo ficticio: catálogo por activo, quince fichas, cinco comprobaciones y cuatro acciones ordenadas.')
