"""Baut die Audit-Seite des Designsystems (Artefakt zum Kommentieren).

Einzige Quelle des Inhalts: docs/designsystem/audit.html. Aussehen und Beispiele kommen nie aus der Vorlage:
- {{app-css}}   = Stile aus index.html
- {{demo:x}}    = Element aus der laufenden App (Testversion mit Demo-Daten), Liste DEMOS
- {{shot:x}}    = Bildausschnitt aus der App in iPhone-Breite, Liste SHOTS
Das Ergebnis ist ein Abbild, nie von Hand ändern.

Aufruf: python3 tools/build-audit.py <ausgabe.html>
"""
import base64, functools, http.server, pathlib, re, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1]).resolve()
tmp = pathlib.Path(tempfile.mkdtemp())
subprocess.run([sys.executable, str(ROOT/'tools'/'build-preview.py'), str(tmp/'index.html')], check=True, capture_output=True)

# Zustand herstellen (JS), dann Element holen. Reihenfolge ist wichtig: spätere Schritte bauen auf früheren auf.
T = "__bb.state.view=null;__bb.ACT.sheetClose();"
DEMOS = [
 ('nav-tab',        T+"__bb.state.tab='today';__bb.render()", "#tabbar"),
 ('nav-plan',       "", ".plan-btn"),
 ('karte-today',    "", ".due-card"),
 ('zeile-aufklapp-oeffnen', "C.x=1", "#main .row.split"),
 ('zeile-monat',    T+"__bb.state.tab='months';__bb.render()", "#main .list .row"),
 ('karte-monat',    "", ".due-card"),
 ('zeile-konto',    T+"__bb.state.tab='settings';__bb.render()", "[data-act=accEdit]"),
 ('zeile-funktion', "", "[data-act=roleEdit]"),
 ('zeile-einstellung', "", "label.row"),
 ('auswahl-segment', "", ".seg"),
 ('zeile-export',   "", "[data-act=exportJson]"),
 ('zeile-hinzu',    "", ".row.add"),
 ('zeile-position', "__bb.state.view={type:'template'};__bb.render()", ".row[data-item=miete]"),
 ('zeile-gruppe',   "", ".row.head"),
 ('zeile-nav',      "", ".row.nav"),
 ('zeile-rechnen',  "", ".calc"),
 ('nav-zurueck',    "", ".back"),
 ('titel-abschnitt', "", ".sec-title"),
 ('karte-verteilt', "", ".avail"),
 ('auswahl-liste',  "document.querySelector('[data-item=miete]').click()", "#layer [role=radiogroup]"),
 ('auswahl-konto',  "", "#layer select[data-f=account]@.field"),
 ('feld-text',      "", "#layer input[data-f=name]@.field"),
 ('feld-betrag',    "", "#layer input[data-f=amount]@.field"),
 ('feld-schalter',  "", "#layer .field.sw"),
 ('button-loeschen', "", "#layer .btn.danger"),
 ('sheet-kopf',     "", "#layer .sheet-head"),
 ('zeile-kontowahl', "__bb.ACT.sheetClose();__bb.state.view=null;__bb.state.tab='settings';__bb.render();document.querySelector('[data-act=roleEdit]').click()", "#layer .row.opt"),
 ('zeile-kontowahl-gesperrt', "", "#layer .row.opt:disabled"),
 ('zeile-restbetrag', T+"__bb.ACT.stepRest({dataset:{id:C.id}})", "#layer label.row"),
 ('block-betrag',   "__bb.ACT.sheetClose();C.close.rest={essen:45,freizeit:0,kleidung:0,haushalt:0};__bb.ACT.stepReserve({dataset:{id:C.id}})", "#layer .expect"),
 ('button-haupt',   "", "#layer .btn.wide"),
 ('button-zweit',   "", "#layer .btn.plain"),
 ('chip-laeuft',    T+"__bb.state.view={type:'month',id:C.id};__bb.render()", ".page-sub .chip"),
 ('dialog',         "C.close.reserve={account:'a_reserve',soll:1,ist:1,alloc:[]};__bb.ACT.closeMonth({dataset:{id:C.id}})", ".dialog"),
 ('toast',          "document.querySelector('.dialog [data-v=yes]').click()", "#toast"),
 ('chip-offen',     "__bb.state.view={type:'month',id:N.id};N.start.salary=true;N.bills.forEach((b,i)=>b.arrived=i>0);__bb.render()", ".page-sub .chip"),
 ('karte-offen',    "", ".avail"),
 ('schritt-fertig', "", "#st-stepSalary"),
 ('schritt-teil',   "", "#st-stepReview"),
 ('schritt-gesperrt', "", "#st-stepTransfers"),
 ('button-gesperrt', "", "[data-act=startMonth]"),
 ('zeile-hinweis',  "", ".note"),
 ('zeile-notiz',    "", "[data-act=toggleNote]@.row"),
 ('auswahl-chips',  "__bb.ACT.stepReview({dataset:{id:N.id}});__bb.ACT.addBill({dataset:{id:N.id}});document.querySelector('#layer .chipbtn').click()", "#layer .chips"),
 ('zeile-aufklappen', T+"__bb.state.view={type:'month',id:N.id};N.bills.forEach(b=>b.arrived=true);N.items.find(i=>i.id==='generell').amount+=45;__bb.render();__bb.ACT.stepTransfers({dataset:{id:N.id}});__bb.ACT.sentAll({dataset:{id:N.id}});__bb.ACT.stepTransfers({dataset:{id:N.id}})", "#layer .row.split"),
 ('zeile-warnung',  "__bb.ACT.sheetClose();N.items.find(i=>i.id==='freizeit').amount+=50;N.items.find(i=>i.id==='generell').amount-=50;__bb.render();__bb.ACT.stepTransfers({dataset:{id:N.id}});document.querySelector('#layer .check.warn').closest('.row').querySelector('[data-act=xToggle]').click()", "#layer .check.warn@.row"),
 ('zeile-unter',    "", "#layer .row.xsub"),
 ('schritt-warnung', T+"__bb.state.view={type:'month',id:N.id};__bb.render()", "#st-stepTransfers"),
 ('zeile-ausgleich', "N.bills.forEach(b=>b.paid=true);{const s=__bb.provisionSoll(N);N.start.provision={soll:s,ist:s-50,balanced:true,via:'reserve'}};__bb.ACT.stepProvision({dataset:{id:N.id}})", "#layer [data-act=provFixSent]"),
]
SHOTS = [
 ('abstand-position', T+"__bb.state.view={type:'template'};__bb.render()", ".row[data-item=miete]"),
 ('abstand-konto', T+"__bb.state.tab='settings';__bb.render()", "[data-act=accEdit]"),
 ('abgeschnitten', "", ".seg@.row"),
 ('sheet-titel', "N.start.salary=true;__bb.state.view={type:'month',id:N.id};__bb.render();__bb.ACT.stepReview({dataset:{id:N.id}})", "#layer .sheet-head"),
]
GET = r"""sel=>{ const [q,up]=sel.split('@'); let e=document.querySelector(q); if(e&&up) e=e.closest(up); if(!e) return null; const c=e.cloneNode(true);
  for(const x of [c,...c.querySelectorAll('*')]){ for(const a of [...x.attributes]) if(a.name==='id'||(a.name.startsWith('data-')&&a.name!=='data-theme')||a.name==='onclick') x.removeAttribute(a.name);
    if(x.matches('button,input,select')) x.setAttribute('tabindex','-1'); if(x.matches('input')) x.setAttribute('value',e.querySelector('input')?e.querySelector('input').value:''); }
  c.classList.remove('flash'); return c.outerHTML; }"""
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp)))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
demo, shot = {}, {}
def load(b, **kw):
    pg = b.new_page(**kw); pg.goto('http://127.0.0.1:%d/' % srv.server_address[1]); pg.wait_for_timeout(600)
    pg.evaluate("()=>window.__resetDemo('history')"); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{ window.C=__bb.curMonth(); window.N=__bb.nextDraft(); }"); return pg
with sync_playwright() as p:
    b = p.webkit.launch(); pg = load(b, viewport={'width': 1180, 'height': 820})
    for name, js, sel in DEMOS:
        if js: pg.evaluate("()=>{"+js+"}"); pg.wait_for_timeout(220)
        demo[name] = pg.evaluate(GET, sel)
        if not demo[name]: sys.exit('Beispiel nicht gefunden: '+name)
    pg = load(b, viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    for name, js, sel in SHOTS:
        if js: pg.evaluate("()=>{"+js+"}"); pg.wait_for_timeout(350)
        q, _, up = sel.partition('@')
        h = pg.evaluate_handle("([q,up])=>{let e=document.querySelector(q);return up?e.closest(up):e}", [q, up])
        shot[name] = 'data:image/png;base64,'+base64.b64encode(h.as_element().screenshot()).decode()
    b.close()
srv.shutdown()
src = (ROOT/'index.html').read_text(encoding='utf-8')
css = src[src.index('<style>')+7:src.index('</style>')]
page = (ROOT/'docs'/'designsystem'/'audit.html').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{demo:([\w-]+)\}\}', page))
page = page.replace('{{app-css}}', css)
page = re.sub(r'\{\{demo:([\w-]+)\}\}', lambda m: demo[m.group(1)], page)
page = re.sub(r'\{\{shot:([\w-]+)\}\}', lambda m: shot[m.group(1)], page)
assert '{{' not in page, 'Platzhalter übrig: '+page[page.index('{{'):][:60]
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(page, encoding='utf-8')
print('Audit geschrieben:', out, len(page), 'Zeichen · nicht verwendet:', sorted(set(demo)-used))
