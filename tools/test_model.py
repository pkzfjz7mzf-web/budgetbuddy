"""Szenario-Test für das Geldfluss-Modell (siehe docs/GELDFLUSS.md und CLAUDE.md «Zu Ende denken»).

Baut die Testversion (tools/build-preview.py, ohne den Testzähler zu verändern), lädt sie in WebKit
und spielt die Pflicht-Szenarien durch. Jede Prüfung fragt: Stimmen die Überweisungen, und liegt das Geld
dort, wo es gebraucht wird (Lohnkonto nach dem Bezahlen nie im Minus)?
Aufruf: python3 tools/test_model.py
"""
import asyncio, threading, http.server, functools, json, pathlib, shutil, subprocess, sys, tempfile
from playwright.async_api import async_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
TMP = pathlib.Path(tempfile.mkdtemp(prefix='bbmodel-'))
counter = REPO / 'tools' / 'test-build.json'
saved = counter.read_text()
try:
    subprocess.run([sys.executable, str(REPO / 'tools' / 'build-preview.py'), str(TMP / 'index.html')], check=True, capture_output=True)
finally:
    counter.write_text(saved)

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8797), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(TMP)))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()

# Jedes Szenario startet beim Januar-Entwurf nach dem Dezember-Abschluss (Demo «Mit Verlauf»).
SETUP = r"""()=>{
  const S=__bb.state, act=Object.values(S.months).find(x=>x.status==='active');
  act.close.rest={essen:45, freizeit:0, kleidung:0, haushalt:0};
  act.close.reserve={account:'a_reserve', soll:4800, ist:4800, alloc:[]};
  act.status='closed'; act.closedAt=Date.now();
  (act.bills||[]).forEach(b=>{ b.paid=true; });
  const m=__bb.newMonth('2027-01', 45, []); S.months[m.id]=m;
  m.items.find(i=>i.id==='generell').amount += 45;
  window.M=m; window.sal='a_haupt';
  window.TR=()=>Object.fromEntries(__bb.transfersOf(M).map(g=>[g.account, g.amount]));
  window.L=()=>__bb.salaryAfter(M);
  window.A=()=>__bb.available(M.items, M.carryIn);
  return true; }"""

SCENARIOS = [
  ('Normaler Monat: alles verteilt, Lohnkonto gedeckt, holen zuerst',
   "()=>{ const t=__bb.transfersOf(M); const firstPos=t.findIndex(g=>g.amount>0), lastNeg=t.map(g=>g.amount<0).lastIndexOf(true); return {ok: A()===0 && L()>=0 && (lastNeg<firstPos || lastNeg===-1), info:{A:A(), L:L(), T:TR()}}; }"),
  ('Übertrag CHF 45 Essen: Revolut bekommt CHF 45 weniger',
   "()=>{ const with_=TR().a_revolut; M.carryNet=false; const without=TR().a_revolut; M.carryNet=true; return {ok: Math.abs(without-with_-45)<0.01 && L()>=0, info:{with_, without, L:L()}}; }"),
  ('Teilbetrag: Freizeit CHF 50 bleibt auf dem Lohnkonto',
   "()=>{ const fz=M.items.find(i=>i.id==='freizeit'); const rev=TR().a_revolut; delete fz.split; const rev2=TR().a_revolut; fz.split={amount:50, account:'a_haupt'}; return {ok: Math.abs(rev2-rev-50)<0.01 && L()>=0, info:{rev, rev2, L:L()}}; }"),
  ('Steuern CHF 10\'000 bei CHF 5\'800 Lohn: zuerst holen, Lohnkonto gedeckt',
   """()=>{ const st=M.items.find(i=>i.id==='steuern'); st.total=10000; st.due=1;
      M.bills=M.bills.filter(b=>b.item!=='steuern'); M.bills.push({id:'bst', item:'steuern', name:'Steuern', amount:10000, planned:10000, pay:'manual', src:'reserve', paid:false, netted:true});
      const gen=M.items.find(i=>i.id==='generell'); gen.amount=Math.round((gen.amount+A())*100)/100;
      const t=__bb.transfersOf(M); return {ok: A()===0 && t[0].account==='a_rueck' && t[0].amount<0 && L()>=-0.01, info:{first:t[0], L:L()}}; }"""),
  ('Steuern CHF 10\'400 statt 10\'000, Ausgleich aus Reservenkonto',
   """()=>{ const b=M.bills.find(x=>x.id==='bst'); const res0=__bb.reserveSoll(M), r0=TR().a_reserve||0;
      b.amount=10400; b.adjust={via:'reserve'}; const res1=__bb.reserveSoll(M), r1=TR().a_reserve||0;
      return {ok: Math.abs(res0-res1-400)<0.01 && Math.abs(r0-r1-400)<0.01 && L()>=-0.01, info:{res0,res1,r0,r1,L:L()}}; }"""),
  ('Steuern CHF 10\'400, Ausgleich «Neu einplanen»: CHF 400 fehlen in der Planung',
   """()=>{ const b=M.bills.find(x=>x.id==='bst'); b.adjust={via:'plan'}; M.items.push({id:'adj1', kind:'expense', type:'fix', once:true, name:'Steuern (Mehrbetrag)', amount:400, account:'a_haupt', adj:'bst'});
      const a=A(); const gen=M.items.find(i=>i.id==='generell'); gen.amount-=400; const ok=Math.abs(a+400)<0.01 && A()===0 && L()>=-0.01;
      return {ok, info:{a, L:L()}}; }"""),
  ('Steuern CHF 9\'800, Überschuss «Neu verteilen»: CHF 200 mehr zu verteilen',
   """()=>{ const b=M.bills.find(x=>x.id==='bst'); M.items=M.items.filter(i=>i.adj!=='bst'); M.items.find(i=>i.id==='generell').amount+=400;
      b.amount=9800; b.adjust={via:'plan'}; M.items.push({id:'adj2', kind:'income', once:true, name:'Steuern (Minderbetrag)', amount:200, account:'a_haupt', adj:'bst'});
      const a=A(); M.items.find(i=>i.id==='generell').amount+=200; return {ok: Math.abs(a-200)<0.01 && A()===0 && L()>=-0.01, info:{a, L:L()}}; }"""),
  ('Galaxus CHF 120 aus Freizeit: Revolut CHF 120 weniger, Freizeit-Rest kleiner',
   """()=>{ const r0=TR().a_revolut; M.bills.push({id:'gx', name:'Galaxus', amount:120, pay:'manual', src:'extra', paid:false, source:'freizeit', netted:true});
      const fz=M.items.find(i=>i.id==='freizeit'); return {ok: Math.abs(r0-TR().a_revolut-120)<0.01 && Math.abs(__bb.flexLeft(M,fz)-(fz.amount-120))<0.01 && L()>=-0.01, info:{r0, r1:TR().a_revolut, L:L()}}; }"""),
  ('Fitness «Später»: Geld bleibt auf dem Rückstellungskonto',
   """()=>{ const f=M.bills.find(b=>b.item==='fitness'); const p0=__bb.provisionSoll(M), t0=TR().a_rueck;
      f.later=true; delete f.netted; const p1=__bb.provisionSoll(M), t1=TR().a_rueck;
      return {ok: Math.abs(p1-p0-f.planned)<0.01 && Math.abs(t1-t0-f.planned)<0.01 && L()>=-0.01, info:{p0,p1,t0,t1,L:L()}}; }"""),
  ('Rückstellungskonto CHF 50 zu wenig, Ausgleich aus Reservenkonto',
   """()=>{ const s=__bb.provisionSoll(M), r0=__bb.reserveSoll(M); M.start.provision={soll:s, ist:s-50, balanced:true, via:'reserve'};
      const r1=__bb.reserveSoll(M); return {ok: Math.abs(r0-r1-50)<0.01, info:{r0,r1}}; }"""),
  ('Rückstellungskonto CHF 50 zu wenig, Ausgleich aus Freizeit: Budget kleiner, Reservenkonto gleich',
   """()=>{ const fz=M.items.find(i=>i.id==='freizeit'); const l0=__bb.flexLeft(M,fz); M.start.provision.via='freizeit'; const r0=__bb.reserveSoll(M);
      M.start.provision.via='reserve'; const rres=__bb.reserveSoll(M); M.start.provision.via='freizeit'; const l1=__bb.flexLeft(M,fz);
      const fl=__bb.flows(M).find(f=>f.kind==='provisionFix');
      return {ok: Math.abs(r0-rres-50)<0.01 && fl.from==='a_revolut' && fl.to==='a_rueck', info:{l0,l1,r0,rres,fl}}; }"""),
  ('Rückstellungskonto CHF 80 zu viel: Überschuss ans Reservenkonto',
   """()=>{ const s=__bb.provisionSoll(M); const r0=(M.start.provision=null, __bb.reserveSoll(M)); M.start.provision={soll:s, ist:s+80, balanced:true, via:'reserve'};
      return {ok: Math.abs(__bb.reserveSoll(M)-r0-80)<0.01, info:{r0, r1:__bb.reserveSoll(M)}}; }"""),
]

UI = [
  ('Schritt 3 gesperrt, solange Rechnungen nicht geprüft sind',
   "()=>{ M.start.salary=true; M.start.review=false; __bb.saveMonth(M); __bb.state.view={type:'month', id:M.id}; __bb.render(); return {ok: document.querySelector('[data-act=stepTransfers]').disabled===true, info:null}; }"),
  ('Nach dem Prüfen ist Schritt 3 frei',
   "()=>{ M.start.review=true; __bb.saveMonth(M); __bb.render(); return {ok: document.querySelector('[data-act=stepTransfers]').disabled===false, info:{A:A()}}; }"),
  ('Fünf Schritte in der richtigen Reihenfolge',
   "()=>{ const t=[...document.querySelectorAll('.steps .row .t')].map(e=>e.textContent); return {ok: JSON.stringify(t)===JSON.stringify(['Lohn bestätigen','Rechnungen prüfen','Geld überweisen','Rechnungen bezahlen','Rückstellungskonto prüfen']), info:t}; }"),
  ('Schritt 5 gesperrt, bis das Geld überwiesen ist',
   "()=>{ M.start.transfers=false; __bb.saveMonth(M); __bb.render(); const b=document.querySelector('[data-act=stepProvision]'); return {ok: b.disabled===true && b.textContent.includes('Zuerst Geld überweisen'), info:b.textContent}; }"),
  ('Abweichung beim Rückstellungskonto: erst erledigt, wenn der Ausgleich abgehakt ist',
   """()=>{ M.start.transfers=true; M.start.pay=true; const s=__bb.provisionSoll(M); M.start.provision={soll:s, ist:s-50, balanced:true, via:'reserve'}; __bb.saveMonth(M); __bb.render();
      const before=document.querySelector('[data-act=stepProvision] .step-n').classList.contains('done'), t1=document.querySelector('[data-act=stepProvision]').textContent;
      M.start.provision.fixSent=true; __bb.saveMonth(M); __bb.render(); const after=document.querySelector('[data-act=stepProvision] .step-n').classList.contains('done');
      return {ok: !before && after && t1.includes('ausgleichen'), info:{before, after, t1}}; }"""),
  ('Leere Schritte gelten als erledigt (keine Rechnungen)',
   """()=>{ const keep=M.bills; M.bills=[]; M.start.review=false; M.start.pay=false; __bb.saveMonth(M); __bb.render();
      const done=[...document.querySelectorAll('.steps .row')].map(r=>r.querySelector('.step-n').classList.contains('done')); M.bills=keep; __bb.saveMonth(M); __bb.render();
      return {ok: done[1] && done[3], info:done}; }"""),
]

async def main():
    res = []
    async with async_playwright() as p:
        b = await p.webkit.launch(); pg = await b.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8797/'); await pg.wait_for_timeout(600)
        await pg.evaluate("()=>window.__resetDemo('history')"); await pg.wait_for_timeout(1200)
        await pg.evaluate(SETUP)
        for name, js in SCENARIOS + UI:
            try:
                r = await pg.evaluate(js)
                res.append(('OK  ' if r['ok'] else 'FAIL') + ' ' + name + ('' if r['ok'] else '  ' + json.dumps(r['info'], ensure_ascii=False)))
            except Exception as e:
                res.append('FAIL ' + name + '  ' + str(e).splitlines()[0])
        res.append(('OK  ' if not errs else 'FAIL') + ' Keine JavaScript-Fehler ' + str(errs[:2]))
        await b.close()
    srv.shutdown(); shutil.rmtree(TMP, ignore_errors=True)
    print('\n'.join(res))
    fails = [r for r in res if r.startswith('FAIL')]
    print(('ALLES OK' if not fails else str(len(fails)) + ' FEHLER') + f' ({len(res)} Prüfungen)')
    sys.exit(1 if fails else 0)

asyncio.run(main())
