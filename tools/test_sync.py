"""Mehrere Geräte: prüft das Speichern mit der echten Supabase-Bibliothek (vendor/supabase.js) gegen einen nachgebildeten Server.

Der Server verhält sich wie PostgREST: PATCH mit Filter auf updated_at ändert nur passende Zeilen, POST auf eine bestehende Zeile gibt 23505,
Zeitstempel kommen im Format von Postgres zurück. Jedes Gerät ist ein eigener Browser-Kontext (eigener Speicher).
Aufruf: python3 tools/test_sync.py   Mit «--app <index.html>» lässt sich eine andere Fassung prüfen (z. B. die Live-Version als Gegenprobe).
"""
import datetime, functools, http.server, json, pathlib, random, shutil, subprocess, sys, tempfile, threading, urllib.parse
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(sys.argv[sys.argv.index('--app')+1]) if '--app' in sys.argv else ROOT/'index.html'
UID = '11111111-1111-1111-1111-111111111111'
res = []
def ok(n, c): res.append(bool(c)); print(('OK  ' if c else 'FAIL')+' '+n)
def ts(v): return datetime.datetime.fromisoformat(v.replace('Z', '+00:00')).astimezone(datetime.timezone.utc)
def pg(d):
    f = ('%06d' % d.microsecond).rstrip('0'); return d.strftime('%Y-%m-%dT%H:%M:%S')+('.'+f if f else '')+'+00:00'
class Srv(http.server.SimpleHTTPRequestHandler):
    db, lock, writes = {}, threading.Lock(), []
    def log_message(self, *a): pass
    def out(self, code, body):
        b = json.dumps(body).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)
    def api(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); n = int(self.headers.get('Content-Length') or 0); body = json.loads(self.rfile.read(n)) if n else None
        if u.path.startswith('/auth/'):
            return self.out(200, {'access_token': 'a.b.c', 'token_type': 'bearer', 'expires_in': 360000, 'expires_at': 4102444800, 'refresh_token': 'r', 'user': {'id': UID, 'email': 'a@example.ch', 'aud': 'authenticated'}})
        t = u.path.split('/')[-1]
        with self.lock:
            tab = self.db.setdefault(t, {})
            def match(r):
                for k, v in q.items():
                    if k in ('select', 'on_conflict', 'columns'): continue
                    v = v[3:]
                    if (ts(v) != r['updated_at']) if k == 'updated_at' else (r.get(k) != v): return False
                return True
            view = lambda r: {k: (pg(r[k]) if k == 'updated_at' else r[k]) for k in (q.get('select') or 'data').split(',')}
            if self.command == 'GET': return self.out(200, [view(r) for r in tab.values() if match(r)])
            self.writes.append((self.command, t))
            if self.command == 'POST':
                upsert = 'resolution=merge-duplicates' in (self.headers.get('Prefer') or ''); k = body.get('id', 'me')
                if k in tab and not upsert: return self.out(409, {'code': '23505', 'message': 'duplicate key value', 'details': None, 'hint': None})
                tab[k] = dict(body, updated_at=ts(body['updated_at'])); return self.out(201, [view(tab[k])] if q.get('select') else [])
            hit = [r for r in tab.values() if match(r)]
            for r in hit: r['data'] = body['data']; r['updated_at'] = ts(body['updated_at'])
            return self.out(200, [view(r) for r in hit])
    def do_GET(self): return self.api() if self.path.startswith(('/rest/', '/auth/')) else super().do_GET()
    do_POST = do_PATCH = api
tmp = pathlib.Path(tempfile.mkdtemp()); shutil.copy(APP, tmp/'index.html'); shutil.copytree(ROOT/'vendor', tmp/'vendor'); shutil.copytree(ROOT/'icons', tmp/'icons')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Srv, directory=str(tmp))); URL = 'http://127.0.0.1:%d' % srv.server_address[1]
(tmp/'config.js').write_text("window.BB_CONFIG={supabaseUrl:'%s',supabaseKey:'k'};" % URL)
threading.Thread(target=srv.serve_forever, daemon=True).start()
# Demo-Daten der Testumgebung als Startbestand der Datenbank
seed = subprocess.run(['node', '-e', "const L={};global.localStorage={getItem:k=>L[k]??null,setItem:(k,v)=>{L[k]=v},removeItem:k=>{delete L[k]}};global.window=global;global.location={reload(){}};require('%s');console.log(L['budgetbuddy.preview.db'])" % (ROOT/'tools/preview-mock.js')], capture_output=True, text=True, check=True).stdout
SEED = json.loads(seed)
def reset():
    now = ts('2026-12-01T08:00:00.123456Z'); Srv.db.clear()
    Srv.db.update({'bb_plans': {k: {'id': k, 'user_id': UID, 'data': json.loads(json.dumps(v)), 'updated_at': now} for k, v in SEED['plans'].items()}, 'bb_months': {k: {'id': k, 'user_id': UID, 'data': json.loads(json.dumps(v)), 'updated_at': now} for k, v in SEED['months'].items()}, 'bb_settings': {'me': {'user_id': UID, 'data': {'v': 1, 'payday': 25, 'theme': 'dark'}, 'updated_at': now}}})
with sync_playwright() as pw:
    br = pw.webkit.launch(); errs = []; opened = []
    def device():
        c = br.new_context(viewport={'width': 1180, 'height': 820}); p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e))); opened.append(c)
        p.goto(URL); p.wait_for_selector('#loginForm'); p.fill('#lEmail', 'a@example.ch'); p.fill('#lPw', 'x'); p.click('#loginForm button'); p.wait_for_selector('.page-title,.today-date'); p.wait_for_timeout(700)
        p.evaluate("()=>{ if(document.querySelector('#layer .sheet')) __bb.ACT.sheetClose(); }"); return p
    def fresh(*_):
        for c in opened: c.close()
        opened.clear(); reset()
    def do(p, code, wait=700): r = p.evaluate("()=>{ const S=__bb.state, D=Object.values(S.months).find(m=>m.status==='draft'), A=Object.values(S.months).find(m=>m.status==='active'); "+code+" }"); p.wait_for_timeout(wait); return r
    def month(st): return next(r['data'] for r in Srv.db['bb_months'].values() if r['data']['status'] == st)
    back = lambda p: (p.wait_for_timeout(2100), p.evaluate("()=>window.dispatchEvent(new Event('focus'))"), p.wait_for_timeout(600))
    FILL = "D.start.salary=true; D.bills.forEach(b=>{b.arrived=true}); __bb.saveMonth(D);"

    fresh(); a = device(); b = device()
    ok('Einstellungen aus der Datenbank bleiben beim Laden erhalten', do(b, "return S.settings.theme") == 'dark' and Srv.db['bb_settings']['me']['data']['theme'] == 'dark')
    do(a, "D.bills.forEach(b=>{b.paid=true}); __bb.saveMonth(D);"); do(b, "D.start.salary=true; __bb.saveMonth(D);", 1200)
    m = month('draft'); ok('F1: Gerät mit altem Stand überschreibt nichts, beide Änderungen bleiben', all(x['paid'] for x in m['bills']) and m['start']['salary'] is True)
    ok('F1: Zweites Gerät zeigt danach auch die Änderung des ersten', do(b, "return D.bills.every(x=>x.paid)"))
    back(a); ok('Zurück in der App: neuester Stand geladen', do(a, "return D.start.salary===true"))

    fresh(); a = device(); b = device()
    do(a, FILL); do(b, "__bb.state.view={type:'month',id:D.id}; __bb.ACT.stepReview({dataset:{id:D.id}}); window.K=D; window.B0=D.bills[0];")
    back(b); ok('Offenes Sheet: gleiche Objekte, neuer Stand sichtbar', b.evaluate("()=>K===__bb.state.months[K.id] && K.bills[0]===B0 && B0.arrived===true && [...document.querySelectorAll('#layer [role=checkbox]')].every(e=>e.getAttribute('aria-checked')==='true')"))

    fresh(); a = device(); b = device()
    do(a, "D.start.sent={a_revolut:{amount:1210,lines:{Essen:700}}}; __bb.saveMonth(D);"); do(b, "D.start.sent={a_3a:{amount:588,lines:{}}}; __bb.saveMonth(D);", 1200)
    ok('Zwei Überweisungen auf zwei Geräten abgehakt: beide zählen', sorted(month('draft')['start']['sent']) == ['a_3a', 'a_revolut'])
    do(a, "D.start.provision={soll:100,ist:50,balanced:true,via:'reserve'}; __bb.saveMonth(D);", 1200); do(b, "D.start.provision={soll:100,ist:100,balanced:true}; __bb.saveMonth(D);", 1200)
    ok('Dieselbe Angabe auf beiden geändert: letzte Eingabe gilt als Ganzes, nichts gemischt', month('draft')['start']['provision'] == {'soll': 100, 'ist': 100, 'balanced': True})

    fresh(); a = device(); b = device(); b.context.set_offline(True)
    do(b, "D.bills[0].arrived=true; __bb.saveMonth(D);", 900); ok('Ohne Verbindung: wartet auf dem Gerät, Hinweis sichtbar', b.evaluate("()=>__bb.DB.pending.size>0 && /Nicht gespeichert/.test(document.querySelector('#sync').textContent)"))
    do(a, "D.start.salary=true; __bb.saveMonth(D);"); b.context.set_offline(False); b.reload(); b.wait_for_timeout(1500)
    m = month('draft'); ok('Danach neu geöffnet: offline Erfasstes und Änderung vom anderen Gerät sind beide da', m['start']['salary'] is True and any(x.get('arrived') for x in m['bills']) and b.evaluate("()=>__bb.DB.pending.size") == 0)

    fresh(); a = device(); b = device()
    do(a, "__bb.ACT.addBill({dataset:{id:D.id}});"); a.fill('#layer input[data-f=name]', 'Velo'); a.fill('#layer input[data-f=amount]', '90'); a.click('#layer [data-v=reserve]'); a.click('#layer [data-act=sheetDone]'); a.wait_for_timeout(500)
    do(b, "S.plan.items=S.plan.items.filter(i=>i.id!=='handy'); __bb.saveTemplate();", 1500); back(a)
    ok('Position auf einem Gerät gelöscht, Rechnung auf dem anderen erfasst: beides gilt', not any(i['id'] == 'handy' for i in month('draft')['items']) and any(x['name'] == 'Velo' for x in month('draft')['bills']) and do(a, "return !D.items.some(i=>i.id==='handy')"))

    fresh(); k = next(i for i, r in Srv.db['bb_months'].items() if r['data']['status'] == 'active'); a = device(); d = month('draft')['key']; b = device()
    ok('Neuer Entwurf entsteht nur einmal, keine doppelten Rechnungen', len([r for r in Srv.db['bb_months'].values() if r['data']['status'] == 'draft']) == 1 and len({x['item'] for x in month('draft')['bills']}) == len(month('draft')['bills']))
    Srv.db['bb_months'].pop('privat-'+d); a.close(); c1 = br.new_context(); c2 = br.new_context(); ps = []
    for c in (c1, c2):
        opened.append(c); p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e))); p.goto(URL); p.wait_for_selector('#loginForm'); p.fill('#lEmail', 'a'+'@example.ch'); p.fill('#lPw', 'x'); ps.append(p)
    for p in ps: p.evaluate("()=>document.querySelector('#loginForm button').click()")
    for p in ps: p.wait_for_timeout(1500)
    ok('Zwei Geräte legen denselben Monat gleichzeitig an: ein Monat, keine doppelten Rechnungen', len({x['item'] for x in month('draft')['bills']}) == len(month('draft')['bills']) and all(p.evaluate("()=>__bb.DB.pending.size===0 && !__bb.DB.err") for p in ps))

    fresh(); a = device(); mid = do(a, "return D.id")
    old = json.loads(json.dumps(month('draft'))); old['bills'][0]['arrived'] = True
    a.evaluate("([id,doc,uid])=>{ const c=JSON.parse(localStorage.getItem('budgetbuddy.cache')); delete c.base; localStorage.setItem('budgetbuddy.cache',JSON.stringify(c)); localStorage.setItem('budgetbuddy.pending',JSON.stringify({uid,jobs:[{table:'months',id,doc}]})); }", [mid, old, UID]); a.reload(); a.wait_for_timeout(1300)
    ok('Umstieg von 1.4 mit wartender Änderung: Änderung kommt an', month('draft')['bills'][0].get('arrived') is True)
    n = len(Srv.writes); a.reload(); a.wait_for_timeout(1200); ok('Neu laden ohne Änderung schreibt nichts', len(Srv.writes) == n)
    before = json.dumps(Srv.db['bb_months'][mid]['data'], sort_keys=True); back(a); ok('Nachsehen ohne Änderung schreibt nichts', len(Srv.writes) == n and before == json.dumps(Srv.db['bb_months'][mid]['data'], sort_keys=True))

    # Zusammenführen: Grundregeln mit zufälligen Änderungen
    bad = a.evaluate(r"""()=>{ const M=__bb.merge3, base=JSON.parse(JSON.stringify(Object.values(__bb.state.months).find(m=>m.status==='draft'))), J=x=>JSON.stringify(x), cl=x=>JSON.parse(J(x)); let bad=0, seed=7; const R=n=>(seed=(seed*16807)%2147483647)%n;
      const ops=[d=>{d.bills[R(d.bills.length)].arrived=true},d=>{d.bills[R(d.bills.length)].paid=true},d=>{const i=d.items.filter(x=>x.amount!=null);i[R(i.length)].amount=R(900)+.5},d=>{d.start.salary=true},d=>{d.start.sent['x'+R(9)]={amount:R(99),lines:{}}},d=>{d.items.push({id:'n'+R(1e6),kind:'expense',amount:R(50),once:true})}];
      const sortd=x=>Array.isArray(x)?x.map(sortd):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sortd(x[k])])):x;
      for(let i=0;i<400;i++){ const m=cl(base), t=cl(base), a=ops[R(6)], b=ops[R(6)]; a(m); b(t);
        if(J(sortd(M(base,m,base)))!==J(sortd(m)) || J(sortd(M(base,base,t)))!==J(sortd(t)) || J(sortd(M(base,m,m)))!==J(sortd(m))) bad++;
        const x=M(base,m,t); if(a!==b){ const y=cl(t), s=seed; const paths=(o,n,p='')=>{let r=[];for(const k of new Set([...Object.keys(o||{}),...Object.keys(n||{})])) if(J(o&&o[k])!==J(n&&n[k])){ if(o&&n&&o[k]&&n[k]&&typeof o[k]==='object'&&typeof n[k]==='object') r=r.concat(paths(o[k],n[k],p+'/'+k)); else r.push(p+'/'+k+'='+J(n[k])); } return r;};
          const got=new Set(paths(base,x)), want=[...paths(base,m),...paths(base,t)].filter(q=>!/items\/\d+=.*"n/.test(q)); const keys=want.map(q=>q.split('=')[0]); if(new Set(keys).size===keys.length && want.some(q=>!got.has(q))) bad++; } }
      return bad; }""")
    ok('Zusammenführen: 400 zufällige Paare ohne verlorene Änderung', bad == 0)
    ok('Keine JavaScript-Fehler '+str(errs[:3]), not errs); br.close()
print('ALLES OK (%d Prüfungen)' % len(res) if all(res) else 'FEHLER: %d von %d' % (res.count(False), len(res)))
sys.exit(0 if all(res) else 1)
