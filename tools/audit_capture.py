"""Beweismaterial fürs UX-Audit (docs/designsystem/methode.md): spielt «Monat starten» mit Demo-Daten durch.

Bedient wird die laufende App mit echten Klicks, auf drei Geräten. Pro Zustand entsteht ein Bild (ganze Seite) und eine
Messdatei (jedes sichtbare Element: Text, Grösse, Schrift, Farbe, Kontrast, Rolle, Name).
Aufruf: python3 tools/audit_capture.py <zielordner>
Als Modul: from audit_capture import session  →  with session('iphone') as s: s.start_draft(); s.click('#st-stepSalary'); s.shot('x')
"""
import contextlib, functools, http.server, json, pathlib, shutil, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
DEVICES = {
  'iphone': dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True),
  'ipad':   dict(viewport={'width': 1180, 'height': 820}, device_scale_factor=1, has_touch=True),
  'mac':    dict(viewport={'width': 1440, 'height': 900}, device_scale_factor=1),
}
# Laufenden Demo-Monat abschliessen, damit der nächste Entwurf mit CHF 45 Übertrag startbereit ist.
DRAFT = r"""()=>{ const a=__bb.curMonth(); a.close.rest={essen:45,freizeit:0,kleidung:0,haushalt:0}; const s=__bb.reserveSoll(a);
  a.close.reserve={account:'a_reserve',soll:s,ist:s,alloc:[]}; (a.bills||[]).forEach(b=>{b.paid=true;}); __bb.saveMonth(a); __bb.state.view={type:'month',id:a.id}; __bb.render(); }"""
MEASURE = r"""()=>{ const lum=c=>{const f=c.map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const rgb=s=>{const m=(s.match(/[\d.]+/g)||[]).map(Number);return m.length<4?[...m.slice(0,3),1]:m};
  const bg=e=>{const st=[];for(let x=e;x;x=x.parentElement){const c=rgb(getComputedStyle(x).backgroundColor);if(c[3]>0){st.push(c);if(c[3]>=1)break}}let o=[255,255,255];for(const c of st.reverse())o=o.map((v,i)=>v*(1-c[3])+c[i]*c[3]);return o};
  const op=e=>{let o=1;for(let x=e;x;x=x.parentElement)o*=+getComputedStyle(x).opacity;return o};
  const root=document.querySelector('#layer .sheet, .dialog')||document.body, out={text:[],controls:[]};
  const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
  for(const e of root.querySelectorAll('*')){ if(!vis(e)||e.closest('svg')) continue; const own=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(' ').trim(), r=e.getBoundingClientRect(), cs=getComputedStyle(e);
    if(own){ const b=bg(e), c=rgb(cs.color), o=c[3]*op(e), f=b.map((v,i)=>v*(1-o)+c[i]*o), l=[lum(f),lum(b)].sort((x,y)=>y-x); out.text.push({t:own.slice(0,70),size:cs.fontSize,weight:cs.fontWeight,contrast:+((l[0]+.05)/(l[1]+.05)).toFixed(2),clipped:e.scrollWidth>e.clientWidth+1&&cs.overflow!=='visible',disabled:!!e.closest('[aria-disabled=true],:disabled')}); }
    if(e.matches('button,a,input,select,[role=button],[role=checkbox],[role=radio]')) out.controls.push({tag:e.tagName.toLowerCase(),role:e.getAttribute('role'),label:e.getAttribute('aria-label'),text:(e.innerText||e.value||'').trim().replace(/\s+/g,' ').slice(0,70),w:Math.round(r.width),h:Math.round(r.height),x:Math.round(r.x),y:Math.round(r.y),state:['aria-checked','aria-pressed','aria-expanded','aria-disabled','disabled'].filter(a=>e.hasAttribute(a)).map(a=>a+'='+e.getAttribute(a)).join(' ')}); }
  return out; }"""
_dir = None
def build():
    global _dir
    if _dir: return _dir
    _dir = pathlib.Path(tempfile.mkdtemp(prefix='bbaudit-')); counter = ROOT/'tools'/'test-build.json'; old = counter.read_text()
    try: subprocess.run([sys.executable, str(ROOT/'tools'/'build-preview.py'), str(_dir/'index.html')], check=True, capture_output=True)
    finally: counter.write_text(old)
    return _dir
class Session:
    def __init__(s, page, out, device): s.p, s.out, s.device, s.errors = page, out, device, []; page.on('pageerror', lambda e: s.errors.append(str(e)))
    def js(s, code): r = s.p.evaluate(code); s.p.wait_for_timeout(250); return r
    def click(s, sel, n=0): s.p.locator(sel).nth(n).click(force=True); s.p.wait_for_timeout(450)
    def fill(s, sel, v): s.p.locator(sel).first.fill(v); s.p.wait_for_timeout(250)
    def act(s, a, n=0): s.click('[data-act=%s]' % a, n)
    def start_draft(s):
        s.js(DRAFT); s.act('closeMonth'); s.click('.dialog [data-v=yes]'); s.p.wait_for_timeout(3000)
        s.js("()=>{ window.M=Object.values(__bb.state.months).find(m=>m.status==='draft'); __bb.state.view={type:'month',id:M.id}; __bb.render(); }")
    def shot(s, name):
        s.p.wait_for_timeout(500); d = s.out/s.device; d.mkdir(parents=True, exist_ok=True)
        s.p.screenshot(path=str(d/(name+'.png')), full_page=not s.p.locator('#layer .sheet, .dialog').count())
        (d/(name+'.json')).write_text(json.dumps(s.p.evaluate(MEASURE), ensure_ascii=False, indent=0), encoding='utf-8')
@contextlib.contextmanager
def session(device, out='/tmp/bbaudit'):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(build())))
    srv.RequestHandlerClass.log_message = lambda *a: None; threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.webkit.launch(); pg = b.new_context(**DEVICES[device]).new_page(); pg.goto('http://127.0.0.1:%d/' % srv.server_address[1]); pg.wait_for_timeout(600)
        pg.evaluate("()=>window.__resetDemo('history')"); pg.wait_for_timeout(1500)
        pg.add_style_tag(content='.test-band{display:none!important}')
        try: yield Session(pg, pathlib.Path(out), device)
        finally: b.close(); srv.shutdown()

# ---------- Szenarien «Monat starten» ----------
CLOSE = "()=>{ if(document.querySelector('#layer .sheet')) __bb.ACT.sheetClose(); }"
def salary(s): s.act('stepSalary'); s.act('rcConfirm')
def review(s): s.act('stepReview'); s.act('reviewAll'); s.js(CLOSE)
def distribute(s, shots=False):
    """CHF 45 Übertrag auf «Generell» verteilen."""
    s.click('#main [data-act=editPos][data-item=generell]')
    if shots: s.shot('09-position-aendern')
    s.fill('#layer input[data-f=amount]', '563.17'); s.act('sheetDone')
    if shots: s.shot('10-dialog-vorlage')
    s.click('.dialog [data-v=month]')
def transfer(s): s.act('stepTransfers'); s.act('sentAll'); s.js(CLOSE)
def pay(s): s.act('stepPay'); s.act('billsAllPaid'); s.js(CLOSE)
def normal(s):
    s.p.evaluate("()=>{ __bb.state.tab='today'; __bb.state.view=null; __bb.render(); }"); s.shot('00-today-vor-dem-abschluss')
    s.start_draft(); s.js("()=>{ __bb.state.view=null; __bb.render(); }"); s.shot('01-today-startbereit')
    s.act('openMonth'); s.shot('02-monat-nicht-gestartet')
    s.act('stepSalary'); s.shot('03-lohn-bestaetigen'); s.act('rcEdit'); s.shot('04-lohn-anderer-betrag'); s.js(CLOSE)
    salary(s); s.act('stepReview'); s.shot('05-rechnungen-pruefen'); s.act('toggleArrived'); s.shot('06-rechnungen-eine-eingegangen'); s.act('reviewAll'); s.js(CLOSE)
    s.shot('07-monat-noch-zu-verteilen')
    s.p.locator('#st-stepPay').click(force=True); s.p.wait_for_timeout(350); s.p.screenshot(path=str(s.out/s.device/'08-gesperrten-schritt-angetippt.png')); s.p.wait_for_timeout(1500)
    distribute(s, True); s.shot('11-monat-alles-verteilt')
    s.act('stepTransfers'); s.shot('12-geld-ueberweisen'); s.click('#layer [data-act=xToggle]'); s.shot('13-ueberweisung-aufgeklappt'); s.act('toggleSent'); s.shot('14-eine-ueberwiesen'); s.act('sentAll'); s.js(CLOSE)
    s.shot('15-monat-nach-ueberweisen')
    s.act('stepPay'); s.shot('16-rechnungen-bezahlen'); s.act('billsAllPaid'); s.js(CLOSE)
    s.act('stepProvision'); s.shot('17-rueckstellungskonto'); s.click('#layer [data-act=xToggle]'); s.shot('18-rueckstellungskonto-aufgeklappt'); s.act('rcConfirm'); s.js(CLOSE)
    s.shot('19-monat-bereit'); s.act('startMonth'); s.shot('20-gestartet'); s.js(CLOSE); s.shot('21-monat-laeuft')
    s.js("()=>{ __bb.state.tab='today'; __bb.state.view=null; __bb.render(); }"); s.shot('22-today-danach')
def bills(s):
    s.start_draft(); salary(s); s.act('stepReview'); n=s.p.locator('#layer [data-act=reviewBill]', has_text='Fitness')
    n.click(); s.p.wait_for_timeout(450); s.shot('30-rechnung-oeffnen'); s.fill('#layer input[data-f=amount]', '1320'); s.shot('31-rechnung-hoeher')
    s.act('sheetDone'); s.shot('32-rechnung-hoeher-ohne-wahl'); s.click('#layer .chipbtn', 0); s.shot('33-rechnung-hoeher-gewaehlt')
    s.fill('#layer input[data-f=amount]', '1200'); s.shot('34-rechnung-tiefer'); s.click('#layer .chipbtn', 1); s.act('sheetDone')
    n.click(); s.p.wait_for_timeout(450); s.act('dueMove'); s.shot('35-faelligkeit-verschieben'); s.click('#layer .chipbtn', 1); s.shot('36-faelligkeit-gewaehlt'); s.js(CLOSE); s.js(CLOSE)
    s.js("()=>{ __bb.ACT.stepReview({dataset:{id:M.id}}) }"); s.act('addBill'); s.shot('37-rechnung-hinzufuegen'); s.fill('#layer input[data-f=name]','Galaxus'); s.fill('#layer input[data-f=amount]','120')
    s.p.locator('#layer .chipbtn', has_text='Freizeit').click(); s.p.wait_for_timeout(300); s.shot('38-rechnung-aus-budget')
def tax(s):
    s.start_draft()
    s.js("""()=>{ const k=+M.key.split('-')[1], st=M.items.find(i=>i.id==='steuern'); st.total=10000; st.due=k; M.bills=M.bills.filter(b=>b.item!=='steuern');
      M.bills.push({id:'bst',item:'steuern',name:'Steuern',amount:10000,planned:10000,pay:'manual',src:'reserve',paid:false,netted:true}); const g=M.items.find(i=>i.id==='generell'); g.amount=Math.round((g.amount+__bb.available(M.items,M.carryIn))*100)/100; __bb.saveMonth(M); __bb.render(); }""")
    s.shot('40-steuern-monat'); salary(s); review(s); s.act('stepTransfers'); s.shot('41-steuern-ueberweisen'); s.click('#layer [data-act=xToggle]'); s.shot('42-steuern-aufgeklappt')
def changed(s):
    s.start_draft(); salary(s); review(s); distribute(s); transfer(s)
    s.js("()=>{ M.items.find(i=>i.id==='freizeit').amount+=50; M.items.find(i=>i.id==='generell').amount-=50; __bb.saveMonth(M); __bb.render(); }"); s.shot('50-plan-geaendert')
    s.act('stepTransfers'); s.shot('51-differenz-ueberweisen'); s.p.locator('#layer .check.warn').first.locator('xpath=ancestor::div[contains(@class,"row")][1]').locator('[data-act=xToggle]').click(); s.p.wait_for_timeout(400); s.shot('52-differenz-aufgeklappt')
def provision(s):
    s.start_draft(); salary(s); review(s); distribute(s); transfer(s); pay(s); s.act('stepProvision'); s.act('rcEdit'); s.shot('60-anderer-stand')
    v=s.js("()=>(__bb.provisionSoll(M)-50).toFixed(2)"); s.fill('#layer input[data-f=ist]', v); s.shot('61-stand-zu-tief'); s.click('#layer .chipbtn', 0); s.shot('62-ausgleich-gewaehlt'); s.act('rcSave'); s.shot('63-ausgleich-abhaken'); s.js(CLOSE); s.shot('64-monat-ausgleich-offen')
def dark(s):
    s.start_draft(); s.js("()=>{ document.documentElement.setAttribute('data-theme','dark'); }"); s.shot('70-dunkel-monat'); s.act('stepReview') if False else None; s.act('stepSalary'); s.shot('71-dunkel-lohn')
def ready(s): s.start_draft(); salary(s); review(s); distribute(s); transfer(s)
def belege(s):
    """Belegbilder zu einzelnen Befunden (docs/designsystem/befunde-start.json)."""
    s.start_draft(); s.js("()=>{ __bb.ACT.addBill({dataset:{id:M.id}}) }"); s.fill('#layer input[data-f=name]','Jacke'); s.fill('#layer input[data-f=amount]','200'); s.p.locator('#layer .chipbtn',has_text='Kleidung').click(); s.shot('80-budget-im-minus'); s.js(CLOSE)
    s.act('toggleSidebar'); s.shot('81-seitenleiste'); s.act('toggleSidebar')
    s.js("()=>__bb.ACT.stepReview({dataset:{id:M.id}})"); s.p.locator('#layer [data-act=reviewBill]',has_text='Fitness').click(); s.p.wait_for_timeout(400); s.fill('#layer input[data-f=amount]','1200'); s.click('#layer .chipbtn',1); s.act('sheetDone'); s.js(CLOSE); s.act('stepSalary'); s.shot('82-lohn-mit-minderbetrag'); s.js(CLOSE)
def belege2(s):
    ready(s); s.js("()=>{ __bb.state.view=null; __bb.state.tab='today'; __bb.render(); }"); s.shot('83-today-nach-unterbruch'); s.act('openMonth')
    s.js("()=>{ M.items.find(i=>i.id==='freizeit').amount+=50; M.items.find(i=>i.id==='generell').amount-=50; __bb.saveMonth(M); __bb.render(); }"); s.act('stepTransfers'); s.shot('84-ausruf-vorher')
    b=s.p.locator('#layer [data-act=toggleSent][data-acc=a_revolut]'); b.click(); s.p.wait_for_timeout(300); b.click(); s.shot('85-ausruf-nach-zwei-tipps'); s.js(CLOSE)
def meldung(s):
    s.js(DRAFT); s.act('closeMonth'); s.click('.dialog [data-v=yes]'); s.p.locator('#st-stepSalary').click(); s.p.wait_for_timeout(300); d=s.out/s.device; d.mkdir(parents=True, exist_ok=True); s.p.screenshot(path=str(d/'86-meldung-ueber-button.png'))
SCENARIOS = [normal, bills, tax, changed, provision, dark, belege, belege2, meldung]
if __name__ == '__main__':
    out = sys.argv[1]
    for d in DEVICES:
        for sc in SCENARIOS:
            with session(d, out) as s:
                sc(s); print(d, sc.__name__, 'OK' if not s.errors else s.errors)
