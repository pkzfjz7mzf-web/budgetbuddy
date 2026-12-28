"""End-to-End-Test der echten App gegen ein simuliertes Supabase (tools/test-mock.js).

Prüft Login, Ersteinrichtung, Speichern in bb_-Tabellen, Laden nach Neustart, Offline-Start über den
Service Worker mit Nachreichen, Export, Abmelden nur lokal und die Regeln der geteilten Adresse mit dem Gym-Logbuch.
Aufruf: python3 tools/test_app.py   (braucht Playwright mit Chromium). Muss vor jedem Live-Gang komplett OK sein.
"""
import threading, http.server, functools, json, shutil, tempfile, pathlib, sys
from playwright.sync_api import sync_playwright
REPO=pathlib.Path(__file__).resolve().parent.parent
ROOT=tempfile.mkdtemp(prefix='bbtest-')
shutil.copytree(REPO, ROOT, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.git','tools','docs'))
pathlib.Path(ROOT,'config.js').write_text("window.BB_CONFIG = { supabaseUrl: 'https://mock.supabase.co', supabaseKey: 'sb_publishable_mock' };\n", encoding='utf-8')
shutil.copy(REPO/'tools'/'test-mock.js', pathlib.Path(ROOT,'vendor','supabase.js'))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
PORT=8766
srv=http.server.ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL=f'http://127.0.0.1:{PORT}/'
res=[]
def ok(name, cond): res.append(('OK  ' if cond else 'FAIL')+' '+name)
def db(pg): return pg.evaluate("()=>JSON.parse(localStorage.getItem('mock.db')||'{}')")
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':1180,'height':820})
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror', lambda e: errs.append(str(e)))
    # Gym-Logbuch simulieren: dessen Offline-Speicher liegt schon unter derselben Adresse
    pg.goto(URL+'manifest.webmanifest'); pg.evaluate("async()=>{ const c=await caches.open('gym-logbuch-v4'); await c.put('/gym-test', new Response('gym')); localStorage.setItem('gymlog.ui','{}'); }")
    pg.goto(URL); pg.wait_for_timeout(700)
    ok('Login-Ansicht beim ersten Start', pg.is_visible('#loginForm'))
    ok('Eigener storageKey budgetbuddy.auth', pg.evaluate("()=>window.__mockLog.some(l=>l.op==='createClient' && l.storageKey==='budgetbuddy.auth')"))
    pg.fill('#lEmail','aaron@example.ch'); pg.fill('#lPw','falsch'); pg.click('#loginForm button[type=submit]'); pg.wait_for_timeout(300)
    ok('Falsches Passwort zeigt Fehler', 'fehlgeschlagen' in pg.inner_text('#main'))
    pg.fill('#lEmail','aaron@example.ch'); pg.fill('#lPw','pw123'); pg.click('#loginForm button[type=submit]'); pg.wait_for_timeout(600)
    ok('Nach Login ohne Daten: Willkommen', pg.is_visible('#wName'))
    pg.click('[data-act=createPlan]'); pg.wait_for_timeout(300)
    r=pg.evaluate("()=>({acc:__bb.state.plan.accounts.length, roles:Object.keys(__bb.state.plan.roles).sort().join(',')})")
    ok('Ersteinrichtung: drei Konten mit Funktionen vorbereitet '+str(r), r['acc']==3 and r['roles']=='provision,reserve,salary')
    pg.click('[data-act=accSetupDone]'); pg.wait_for_timeout(200)
    # Einnahme über die Oberfläche erfassen, Konto ist vorausgewählt
    pg.click('[data-act=manage][data-kind=income]'); pg.click('[data-act=tplNew]'); pg.wait_for_timeout(200)
    ok('Neue Einnahme: Lohnkonto vorausgewählt', pg.eval_on_selector('#layer select[data-f=account]','e=>e.value')=='a_salary')
    pg.fill('#layer input[data-f=name]','Lohn'); pg.fill('#layer input[data-f=amount]','5000'); pg.click('[data-act=sheetDone]'); pg.wait_for_timeout(150)
    pg.click('[data-act=sheetDone]'); pg.wait_for_timeout(150)
    pg.evaluate("""()=>{ const P=__bb.state.plan; P.accounts.push({id:'a_rev', name:'Revolut'});
      P.items.push({id:'essen',kind:'expense',type:'flex',name:'Essen',amount:700,account:'a_rev'},
        {id:'miete',kind:'expense',type:'fix',name:'Miete',amount:1500,pay:'auto',account:'a_salary'},
        {id:'steuern',kind:'expense',type:'reserve',name:'Steuern',total:3600,period:12,due:3,pay:'manual'},
        {id:'reserve',kind:'saving',name:'Notgroschen',amount:2500,account:'a_reserve'});
      __bb.savePlan(); __bb.render(); }""")
    pg.wait_for_timeout(500)
    ok('Vorlage geht auf CHF 0.00 auf', 'Alles verteilt' in pg.inner_text('.avail'))
    pg.click('[data-act=finishSetup]'); pg.wait_for_timeout(700)
    d=db(pg); key=pg.evaluate("()=>__bb.keyForToday()")
    ok('Gespeichert in bb_plans (fertig eingerichtet)', d.get('bb_plans',{}).get('privat',{}).get('ready') is True)
    ok('Aktueller Monat in bb_months angelegt', ('privat-'+key) in d.get('bb_months',{}))
    # Nicht gestarteter Monat folgt der Vorlage
    r=pg.evaluate("""()=>{ const P=__bb.state.plan; P.items.push({id:'etf',kind:'saving',type:'fix',name:'ETF',amount:0,account:'a_salary'}); __bb.saveTemplate();
      const m=Object.values(__bb.state.months).find(x=>x.status==='draft'); return !!m.items.find(i=>i.id==='etf'); }""")
    ok('Nicht gestarteter Monat übernimmt neue Position aus der Vorlage', r)
    log=pg.evaluate("()=>window.__mockLog")
    tables={l['table'] for l in log if l['op']=='from'}
    ok('Nur Tabellen mit Präfix bb_ '+str(sorted(tables)), tables and all(t.startswith('bb_') for t in tables))
    ok('Speichern nur über den bekannten Stand (updated_at), nie blind', any(l['op']=='update' and l.get('rev') for l in log) and all(l['op'] in ('insert','update','from','createClient','signOut') for l in log))
    # Neustart: Daten kommen aus der Datenbank
    pg.reload(); pg.wait_for_timeout(800)
    ok('Nach Neustart: Today mit Monat aus der Datenbank', pg.is_visible('.today-date') and 'Monat starten' in pg.inner_text('#main'))
    # Service Worker: aktiv und löscht keine fremden Caches
    pg.evaluate("()=>navigator.serviceWorker.ready"); pg.wait_for_timeout(500)
    keys=pg.evaluate("async()=>await caches.keys()")
    ok('Service Worker aktiv, eigener Cache budgetbuddy-…, Gym-Cache bleibt '+str(keys), any(k.startswith('budgetbuddy-') for k in keys) and 'gym-logbuch-v4' in keys)
    pg.reload(); pg.wait_for_timeout(800)
    ok('Seite wird vom Service Worker gesteuert', pg.evaluate("()=>!!navigator.serviceWorker.controller"))
    # Offline: Änderung bleibt im Gerät, Start ohne Netz, Nachreichen
    ctx.set_offline(True)
    pg.click('[data-act=tab][data-tab=settings] >> nth=0'); pg.click('[data-act=theme][data-v=dark]'); pg.wait_for_timeout(600)
    pend=pg.evaluate("()=>JSON.parse(localStorage.getItem('budgetbuddy.pending')||'{}')")
    ok('Offline: Änderung wartet im Gerät', any(j['table']=='settings' and j['doc']['theme']=='dark' for j in pend.get('jobs',[])))
    pg.reload(); pg.wait_for_timeout(1200)
    ok('Offline-Start: App läuft mit letztem Stand und wartender Änderung', pg.evaluate("()=>document.documentElement.dataset.theme")=='dark' and pg.is_visible('.page-title'))
    ctx.set_offline(False); pg.evaluate("()=>window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1200)
    ok('Wieder online: Änderung nachgereicht', (db(pg).get('bb_settings') or {}).get('theme')=='dark' and pg.evaluate("()=>__bb.DB.pending.size")==0)
    # Export
    j=json.loads(pg.evaluate("()=>__bb.exportJsonText()"))
    ok('Export JSON enthält Vorlage und Monate', j.get('app')=='BudgetBuddy' and j['plan']['id']=='privat' and len(j['months'])>=1)
    # iPhone-Grösse: nichts ragt seitlich über den Bildschirm
    pg.set_viewport_size({'width':375,'height':812})
    for name, js in [('Today', "()=>{ __bb.state.view=null; __bb.state.tab='today'; __bb.render(); }"), ('Vorlage', "()=>{ __bb.state.view={type:'template'}; __bb.render(); }")]:
        pg.evaluate(js); pg.wait_for_timeout(200)
        sw=pg.evaluate("()=>document.documentElement.scrollWidth")
        ok('iPhone-Breite ohne seitliches Überlaufen: '+name+' ('+str(sw)+' px)', sw<=375)
    pg.set_viewport_size({'width':1180,'height':820}); pg.evaluate("()=>{ __bb.state.view=null; __bb.render(); }")
    # Rechnen im Betragsfeld
    ok('Betragsfeld rechnet: 500+150, 1200-75.50', pg.evaluate("()=>__bb.parseAmt('500+150')")==650 and pg.evaluate("()=>__bb.parseAmt(\"1'200 - 75.50\")")==1124.5 and pg.evaluate("()=>Number.isNaN(__bb.parseAmt('500+'))"))
    # Geteilte Adresse: nur eigene Schlüssel
    ls=pg.evaluate("()=>Object.keys(localStorage)")
    ok('localStorage: nur budgetbuddy.…, gymlog.… unberührt '+str(sorted(ls)), all(k.startswith(('budgetbuddy.','mock.','gymlog.')) for k in ls) and 'gymlog.ui' in ls)
    # Abmelden nur lokal
    pg.click('[data-act=tab][data-tab=settings] >> nth=0'); pg.click('[data-act=logout]'); pg.click('.dialog [data-v=yes]'); pg.wait_for_timeout(1000)
    ok('Abmelden mit scope local', pg.evaluate("()=>JSON.parse(localStorage.getItem('mock.lastSignOutScope'))")=='local')
    ok('Nach Abmelden: Login-Ansicht', pg.is_visible('#loginForm'))
    ok('Keine JavaScript-Fehler '+str(errs[:3]), not errs)
    b.close()
srv.shutdown()
print('\n'.join(res))
fails=[r for r in res if r.startswith('FAIL')]
print(('ALLES OK' if not fails else str(len(fails))+' FEHLER')+f' ({len(res)} Prüfungen)')
sys.exit(1 if fails else 0)
