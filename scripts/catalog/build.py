"""Generate both static sites from one price list. Run from either checkout."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import quote

SOURCE = Path(__file__).resolve().parent
def read(name):
    return json.loads((SOURCE / (name+'.json')).read_text(encoding='utf-8'))

prices = read('prices')
keys = [('documents',), ('start','industrial','follow'), ('assessment','test','extended','verify')]
paths = {
    'es':['/','/servicios.html','/documentacion.html','/ot-check.html','/pruebas-software.html','/sobre-mkdl.html','/contacto.html'],
    'eu':['/','/zerbitzuak.html','/dokumentazioa.html','/ot-check.html','/segurtasun-probak.html','/guri-buruz.html','/kontaktua.html']
}
domains = {'eu':'https://mkdl.eus','es':'https://mkdl.jp'}
def money(n):
    return f'{n:,}'.replace(',','.')

def action(url,label):
    return f'<a class="btn" href="{url}">{label}</a>'

def block(title,text,anchor=''):
    attr=f' id="{anchor}"' if anchor else ''
    return f'<section{attr}><h2>{title}</h2><p>{text}</p></section>'

def generate(lang,root):
    eu=lang=='eu'
    def t(es,eu_text):
        return eu_text if eu else es
    other=t('eu','es')
    base=domains[lang]
    urls=paths[lang]
    data=read(lang)
    groups=data['groups']
    notes=data['notes']
    details=data['details']
    names=t(['Inicio','Servicios','Documentación','OT Check','Software','Sobre MKDL','Contacto'],
            ['Hasiera','Zerbitzuak','Dokumentazioa','OT Check','Softwarea','Guri buruz','Kontaktua'])
    address='mysthrala@'+base[8:]
    pdf='/assets/'+t('MKDL-Servicios','MKDL-Zerbitzuak')+'.pdf'
    logo='/assets/mkdl-logo.svg'
    vat=t(' + IVA',' + BEZa')
    totals={k:money(prices[v]+prices['verify']) for k,v in [('small','test'),('large','extended')]}
    def price(key):
        value=money(prices[key])+' €'
        if key=='documents':
            value=t('Desde '+value,value+'-tik')
        return value+vat
    def link(i,text):
        return f'<a href="{urls[i]}">{text}</a>'
    generated=[pdf[1:]]
    def put(path,text):
        generated.append(path)
        (root/path).write_text(text.strip()+'\n',encoding='utf-8')
    put('assets/catalog.css',(SOURCE/'style.css').read_text())
    def contact(i):
        subject=quote('MKDL | '+names[i]+' | '+t('Consulta','Kontsulta'))
        return f'''<section id="contacto" class="contact" aria-labelledby="contacto-titulo">
  <p class="kicker">Elgoibar · Debabarrena</p>
  <h2 id="contacto-titulo">{t('¿Qué necesitas decidir?','Zer erabaki behar duzu?')}</h2>
  <p id="primer-correo">{t('Cuéntame qué quieres aclarar y para cuándo necesitas el resultado. En el primer mensaje evita contraseñas, configuraciones y documentos confidenciales.','Azaldu zer argitu nahi duzun eta noizko behar duzun erantzuna. Lehen mezuan, ez bidali pasahitzik, konfiguraziorik edo dokumentu konfidentzialik.')}</p>
  <!--email_off--><div class="actions">{action('mailto:'+address+'?subject='+subject,t('Escribir a MKDL','Idatzi MKDLri'))}<a href="mailto:{address}">{address}</a></div><!--/email_off-->
  <p class="channels" id="horario-llamadas"><a href="tel:+34690840360">+34 690 840 360</a> · {t('Lunes a viernes, 8:00–17:00. Respondo en un máximo de tres días laborables.','Astelehenetik ostiralera, 8:00–17:00. Gehienez hiru lanegunetan erantzungo dizut.')}</p>
  <p class="channels">{t('Para coordinar una cita','Hitzordua adosteko')} · <a href="https://wa.me/34690840360" rel="noreferrer">WhatsApp</a> · <a href="https://t.me/mysthrala_kurogane_defense_labs" rel="noreferrer">Telegram</a></p>
</section>'''
    def page(i,title,desc,body):
        nav='\n'.join('<a href="'+u+'"'+(' aria-current="page"' if j==i else '')+'>'+names[j]+'</a>' for j,u in enumerate(urls))
        alt=domains[other]+paths[other][i]
        canon=base+urls[i]
        langlinks='\n'.join(f'<link rel="alternate" hreflang="{l}" href="{domains[l]+paths[l][i]}">' for l in domains)
        legal=' · '.join(f'<a href="/{p}.html">{label}</a>' for p,label in zip(['aviso-legal','privacidad','cookies','accesibilidad','security-policy'],t(['Aviso legal','Privacidad','Cookies','Accesibilidad','Seguridad'],['Lege-oharra','Pribatutasuna','Cookieak','Irisgarritasuna','Segurtasuna'])))
        if i:
            body=f'<div class="intro"><p class="crumb">{link(0,names[0])} / {names[i]}</p><h1>{title}</h1><p class="lead">{desc}</p>'+ (f'<div class="actions">{action(pdf,t("Descargar catálogo (PDF)","Katalogoa deskargatu (PDF)"))}<a href="#contacto">{t("Pedir presupuesto","Aurrekontua eskatu")}</a></div>' if i<5 else '')+'</div>'+body
        put(urls[i][1:] or 'index.html',f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self'; img-src 'self' data:; script-src 'none'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none';">
<title>{title} | MKDL</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#f9f6ef">
<link rel="canonical" href="{canon}">
{langlinks}
<link rel="icon" href="/assets/mkdl-icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/catalog.css?v=20261213b">
<link rel="sitemap" href="/sitemap.xml" type="application/xml">
<link rel="alternate" type="text/markdown" href="/index.md">
<link rel="describedby" type="text/plain" href="/llms.txt">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{lang}_ES">
<meta property="og:title" content="{title} | MKDL">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{base}/assets/mkdl-social-preview.png">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<a class="skip" href="#contenido">{t('Saltar al contenido','Edukira joan')}</a>
<header>
<a href="/" aria-label="MKDL, {names[0]}"><img src="{logo}" alt="Mysthrala Kurogane Defense Labs" width="970" height="226"></a>
<nav aria-label="{t('Navegación principal','Nabigazio nagusia')}">
{nav}
<a href="{alt}" lang="{other}" hreflang="{other}">{t('Euskara','Castellano')}</a>
</nav>
</header>
<main id="contenido" tabindex="-1">
{body}
{contact(i)}
</main>
<footer>
<p>© 2026 Mysthrala Kurogane Defense Labs · Elgoibar, Gipuzkoa</p>
<nav aria-label="{t('Información legal','Lege-informazioa')}">{legal}{t('',' (gaztelaniaz)')}</nav>
<p><a href="https://www.instagram.com/mkdl_kk/" rel="noreferrer">Instagram</a> · <a href="https://x.com/mkdl_kk" rel="noreferrer">X</a></p>
</footer>
</body></html>''')
    catalog=t('Servicios y precios','Zerbitzuak eta prezioak')
    bio=f'''<section id="kalista" class="bio" aria-labelledby="kalista-titulo">
<img src="/assets/kalista-portrait.webp" alt="Kalista" width="600" height="600" loading="lazy">
<div><p class="kicker">{t('Fundadora de MKDL','MKDLren sortzailea')}</p>
<h2 id="kalista-titulo">{t('Soy Kalista','Kalista naiz')}</h2>
<p>{t('Trabajo en Elgoibar y me especialicé en ciberseguridad en Uni Eibar-Ermua. En OT Check hago personalmente la visita y reviso los resultados con tu equipo.','Elgoibarren egiten dut lan. Uni Eibar-Ermuan espezializatu nintzen zibersegurtasunean. OT Check zerbitzuan nik neuk egiten dut bisita, eta zure taldearekin batera aztertzen ditut emaitzak.')}</p>
<p>{t('Mi equipo, MKDLNULL, quedó segundo en','Nire taldeak, MKDLNULLek, bigarren postua lortu zuen')} <a href="https://www.euskadi.eus/gobierno-vasco/-/noticia/2026/cyberlehia-2026/">CyberLehia 2026</a>{t(', una competición de ciberseguridad de Formación Profesional.',' lehiaketan, Lanbide Heziketako taldeen artean.')}</p>
<p><a href="https://www.linkedin.com/in/tears-mysthrala/">{t('Mi trayectoria en LinkedIn','Nire ibilbidea LinkedInen')}</a></p></div></section>'''
    sample=t('Caso ficticio. Los documentos están en castellano.','Fikziozko kasua. Dokumentuak gaztelaniaz daude.')
    example=f'''<section id="ejemplo" class="split"><div><p class="kicker">OT Check · {t('Ejemplo','Adibidea')}</p>
<h2 id="ejemplo-titulo">{t('¿Qué falta por comprobar?','Zer falta da egiaztatzeko?')}</h2>
<p>{t('Pide la copia posterior al último cambio y el registro que identifica la versión. Una copia por sí sola no demuestra que puedas recuperar la máquina.','Eskatu azken aldaketaren osteko kopia eta bertsioa egiaztatzen duen erregistroa. Kopia izateak, berez, ez du bermatzen makina berreskuratu ahal izango denik.')}</p>
<p>{sample}</p>
<div class="actions">{action('/muestra-ot-check.html',t('Leer el informe','Txostena irakurri'))}<a href="/assets/MKDL_Decisiones_y_Plan.pdf">{t('Decisiones y plan','Erabakiak eta plana')} (PDF)</a></div></div><div>'''
    for anchor,(q,a) in zip(['proveedores','copias','comprador'],data['cases'],strict=True):
        example+=f'<details id="situacion-{anchor}"><summary>{q}</summary><p>{a}</p></details>\n'
    example+='</div></section>'
    cards='\n'.join(f'<article><h3>{g[0]}</h3><p>{g[1]}</p>{link(k+2,names[k+2]+t(" · Precio y alcance"," · Prezioak eta irismena"))}</article>' for k,g in enumerate(groups))
    page(0,t('Ciberseguridad industrial en Elgoibar','Industria-zibersegurtasuna Elgoibarren'),data['lead'],f'''
<section class="hero" id="inicio">
<div><p class="kicker">MKDL · Elgoibar, Gipuzkoa</p>
<h1 id="inicio-titulo">{t('Ciberseguridad para tu taller','Zibersegurtasuna zure lantegirako')}</h1>
<p class="lead">{data['lead']}</p>
<div class="actions" id="precio">{action(urls[1],catalog)}<a href="#contacto">{t('Hablar con Kalista','Hitz egin nirekin')}</a></div></div>
<aside class="case"><p class="kicker">{t('Caso ficticio de planta','Lantegiko adibidea · Fikziozkoa')}</p>
<h2 id="caso-portada">{t('Tienes una copia. ¿Podrías volver a arrancar la máquina?','Kopia badago. Baina makina berriro martxan jar liteke?')}</h2>
<p>{t('La copia de los parámetros es anterior al último cambio. ¿Qué prueba debería pedir mantenimiento al proveedor?','Azken aldaketaren aurrekoa da makinaren parametroen kopia. Zein froga eskatu behar dizkio mantentze-taldeak hornitzaileari?')}</p>
<a href="#ejemplo">{t('Ver la decisión y el informe','Ikusi erabakia eta txostena')} →</a></aside></section>
<section id="servicio"><div id="servicio-titulo"><h2 id="ruta-titulo">{t('¿Qué necesita tu empresa?','Zer behar du zure enpresak?')}</h2></div>
<div class="trio" id="home-delivery-title">{cards}</div></section>
{example}
{bio}''')
    def rows(k):
        out=''
        for key,(name,duration,body) in zip(keys[k],groups[k][2],strict=True):
            anchor=' id="verificacion"' if key=='verify' else ''
            out+=f'<article class="row"{anchor}><h3>{name}</h3><p>{body}</p><div class="amount"><strong>{price(key)}</strong><small>{duration}</small></div></article>\n'
        return out
    def listing(k,all_services):
        name=groups[k][0] if all_services else t('Precios y plazos','Prezioak eta epeak')
        anchor=['documentacion','ot','software'][k] if all_services else 'precios'
        h=anchor+'-titulo' if all_services else 'ot-check-titulo'
        original=urls[k+2][1:-5]
        go=action(urls[k+2],names[k+2]+t(' · Detalles',' · Xehetasunak')) if all_services else ''
        alias=f' id="{original}"' if original!=anchor else ''
        return f'''<section id="{anchor}" class="listing"><h2 id="{h}">{name}</h2>
<div class="prices"{alias}>{rows(k)}</div><p class="note">{notes[k]}</p><div class="more">{go}</div></section>'''
    extended='<p class="more"><a href="https://mkdl.jp/assets/MKDL-Ofertas-v2.pdf" hreflang="es">'+t('Ejemplos de presupuestos por semanas (PDF en castellano, 9 páginas)','Asteka antolatutako aurrekontuen adibideak (PDF gaztelaniaz, 9 orrialde)')+'</a></p>'
    page(1,catalog,t('Precios orientativos por proyecto. Antes de contratar acordamos por escrito el alcance, el calendario y el precio cerrado.','Prezio hauek orientagarriak dira, proiektu bakoitzeko. Kontratatu aurretik, irismena, egutegia eta azken prezioa idatziz adostuko ditugu.'),''.join(listing(k,True) for k in range(3))+extended)
    for k,(title,desc,_) in enumerate(groups):
        body=listing(k,False)
        for j,(h,p) in enumerate(details[k]):
            body+=block(h,p.format(**totals),'entrega-titulo' if j==1 else '')
        if k==0:
            body+=block(t('Zona y condiciones','Eremua eta baldintzak'),data['zone']+' '+sample+'<br><a href="https://mkdl.jp/muestra-respuesta.html">'+t('Ejemplo de respuesta','Erantzunaren adibidea')+'</a> · <a href="https://mkdl.jp/detalle-servicio.html">'+t('Condiciones completas','Baldintza guztiak')+'</a>')
        if k==1:
            body+=example+'<p class="more"><a href="/assets/MKDL_Ejemplo_Informe_Gerencia.pdf">'+t('Descargar informe en castellano','Txostena deskargatu gaztelaniaz')+' (PDF)</a></p>'
        page(k+2,title,desc,body)
    page(5,t('Sobre MKDL','Guri buruz'),data['about'],bio+block(t('Publicaciones de Kalista','Kalistaren argitalpenak'),'<a href="https://es.linkedin.com/posts/tears-mysthrala_cybersecmonth-ciberseguridad-pymes-activity-7511733401817718784-5Fcy">'+t('Cómo comprobar una copia','Kopia bat nola egiaztatu')+'</a> · <a href="https://www.linkedin.com/feed/update/urn:li:activity:7522236105757229056/">CyberLehia 2026</a>'))
    page(6,names[6],data['contact'],block(t('Antes de compartir documentos','Dokumentuak partekatu aurretik'),data['privacy']+' <a href="/privacidad.html">'+t('Privacidad','Pribatutasuna (gaztelaniaz)')+'</a>'))
    md='# MKDL · '+catalog+'\n\n'+address+'\n\n'+'\n'.join(f'- [{n}]({base}{u})' for n,u in zip(names,urls))+f'\n- [PDF]({base}{pdf})\n'
    pages=''
    for k,(title,lead,_) in enumerate(groups):
        md+='\n## '+title+'\n\n'+lead+'\n\n'
        section=f'<h1>{title}</h1><p>{lead}</p><aside>{notes[k]}</aside>'
        for key,(n,d,p) in zip(keys[k],groups[k][2]):
            section+=f'<article><b>{price(key)}</b><strong>{n}</strong><small>{d}</small>{p}</article>'
            md+=f'- {n} · {price(key)} · {d}. {p}\n'
        md+='\n'+notes[k]+'\n'
        for h,p in details[k][:3 if k<2 else 1]:
            section+=f'<h2>{h}</h2><p>{p}</p>'
        pages+=sheet(root,section,k+1,address,base+urls[k+2])
    last='<h1>'+t('Condiciones de las pruebas','Software-proben baldintzak')+'</h1>'+''.join(f'<h2>{h}</h2><p>{p.format(**totals)}</p>' for h,p in details[2][1:])
    last+='<aside>'+t('Precios orientativos. El trabajo comienza tras acordar por escrito el contrato, el alcance, los plazos y las condiciones de pago.','Prezio guztiak orientagarriak dira. Kontratua, irismena, epeak eta ordainketa-baldintzak idatziz adostu ondoren hasiko da lana.')+'</aside><p>'+data['contact']+'</p>'
    pages+=sheet(root,last,4,address,base+urls[6])
    from weasyprint import HTML
    style=(SOURCE/'print.css').read_text()
    HTML(string=f'<html lang="{lang}"><title>MKDL | {catalog}</title><style>{style}</style>{pages}</html>',base_url=str(root.resolve())+'/').write_pdf(root/pdf[1:])
    put('index.md',md)
    put('llms.txt',md+'\n'+(SOURCE/'resources.md').read_text().replace('https://mkdl.jp/',base+'/'))

    manifest={path:hashlib.sha256((root/path).read_bytes()).hexdigest() for path in generated}
    if lang=='es':
        for src in SOURCE.iterdir():
            if src.is_file() and src.suffix in ('.json','.css','.py','.md'):
                manifest['scripts/catalog/'+src.name]=hashlib.sha256(src.read_bytes()).hexdigest()
    (root/'scripts/catalog-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')

def sheet(root,body,num,email,url):
    return f'<section><header><img src="assets/mkdl-logo.svg">MKDL / 2026.12</header>{body}<footer><a href="{url}">{url[8:]}</a> · {email}<span>0{num} / 04</span></footer></section>'

if __name__=='__main__':
    if len(sys.argv)!=3:
        sys.exit('python build.py <mkdl.jp> <mkdl.eus>')
    for code,path in zip(['es','eu'],sys.argv[1:]):
        if (Path(path)/'CNAME').read_text().strip()!=domains[code][8:]:
            sys.exit('Wrong checkout: '+path)
    for code,path in zip(['es','eu'],sys.argv[1:]):
        generate(code,Path(path))
