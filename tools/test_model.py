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
  /* Monat nach dem laufenden Demo-Monat (die Demo richtet sich nach dem heutigen Datum). */
  const [y,mo]=act.key.split('-').map(Number), nk=mo===12 ? (y+1)+'-01' : y+'-'+String(mo+1).padStart(2,'0');
  const m=__bb.newMonth(nk, 45, []); S.months[m.id]=m;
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

# Hilfen für die Zustände: alles nach Plan überweisen, alles bezahlen.
HELP = r"""()=>{
  Object.defineProperty(Element.prototype,'ariaDis',{get(){ return !!this.disabled || this.getAttribute('aria-disabled')==='true'; }, configurable:true});
  window.SENDALL=()=>{ M.start.sent={}; __bb.ACT.sentAll({dataset:{id:M.id}}); };
  window.ST=()=>__bb.startState(M);
  window.ROW=acc=>__bb.transferRows(M).find(g=>g.account===acc);
  window.STEP=act=>document.querySelector('[data-act='+act+']');
  return true; }"""

UI = [
  ('Schritt 3 gesperrt, solange Rechnungen nicht geprüft sind',
   "()=>{ M.start.salary=true; M.start.sent={}; M.bills.forEach(b=>{ b.arrived=false; }); __bb.saveMonth(M); __bb.state.view={type:'month', id:M.id}; __bb.render(); return {ok: STEP('stepTransfers').ariaDis===true && !STEP('stepTransfers').textContent.includes('Zuerst'), info:STEP('stepTransfers').textContent}; }"),
  ('Rechnungen prüfen: «x von n eingegangen», teilweise = halb gefüllter Kreis',
   "()=>{ M.bills[0].arrived=true; __bb.render(); const r=STEP('stepReview'); return {ok: ST().review==='part' && r.querySelector('.step-n.part')!==null && r.textContent.includes('1 von '+M.bills.length+' eingegangen'), info:r.textContent}; }"),
  ('Nach dem Prüfen ist Schritt 3 frei',
   "()=>{ M.bills.forEach(b=>{ b.arrived=true; }); __bb.saveMonth(M); __bb.render(); return {ok: STEP('stepTransfers').ariaDis===false && ST().review==='done', info:{A:A()}}; }"),
  ('Fünf Schritte in der richtigen Reihenfolge',
   "()=>{ const t=[...document.querySelectorAll('.steps .row .t')].map(e=>e.textContent); return {ok: JSON.stringify(t)===JSON.stringify(['Lohn bestätigen','Rechnungen prüfen','Geld überweisen','Rechnungen bezahlen','Rückstellungskonto prüfen']), info:t}; }"),
  ('Noch zu verteilen: «Geld überweisen» gesperrt wie jeder Schritt (Nummer, normaler Untertitel), danach frei',
   """()=>{ M.start.sent={}; const g=M.items.find(i=>i.id==='generell'); g.amount-=45; __bb.saveMonth(M); __bb.render(); const r=STEP('stepTransfers'), dis=r.ariaDis, num=r.querySelector('.step-n').textContent==='3', plain=!r.querySelector('.warnc') && r.textContent.includes('überwiesen');
      g.amount+=45; __bb.saveMonth(M); __bb.render(); const free=STEP('stepTransfers').ariaDis===false;
      return {ok: dis && num && plain && free, info:{dis, num, plain, free, t:r.textContent}}; }"""),
  ('Reihenfolge: Schritte 4 und 5 gesperrt, bis Schritt 3 erledigt ist',
   "()=>{ M.start.sent={}; M.start.provision=null; M.bills.forEach(b=>{ if(b.pay!=='auto') b.paid=false; }); __bb.saveMonth(M); __bb.render(); return {ok: STEP('stepPay').ariaDis===true && STEP('stepProvision').ariaDis===true, info:ST().open}; }"),
  ('Geld überweisen: Betrag pro Konto gespeichert, alle überwiesen = erledigt',
   "()=>{ SENDALL(); __bb.render(); const v=Object.values(M.start.sent); return {ok: ST().transfers==='done' && v.every(x=>typeof x.amount==='number' && x.lines) && STEP('stepPay').ariaDis===false && STEP('stepProvision').ariaDis===true, info:{sent:M.start.sent, open:ST().open}}; }"),
  ('Reihenfolge: Schritt 5 frei, sobald alle Rechnungen bezahlt sind',
   "()=>{ M.bills.forEach(b=>{ if(b.pay!=='auto') b.paid=true; }); __bb.saveMonth(M); __bb.render(); const r=STEP('stepProvision').ariaDis===false; M.bills.forEach(b=>{ if(b.pay!=='auto') b.paid=false; }); __bb.saveMonth(M); __bb.render(); return {ok:r, info:ST().open}; }"),
  ('Reihenfolge: Schritt 2 gesperrt bis Lohn bestätigt (zeigt Nummer), Haken aus Today bleiben',
   "()=>{ M.start.salary=false; M.bills.forEach((b,i)=>{ b.arrived=i===0; }); __bb.render(); const dis=STEP('stepReview').ariaDis, part=STEP('stepReview').querySelector('.step-n').textContent==='2', kept=M.bills[0].arrived && ST().review==='part';\n      M.bills.forEach(b=>{ b.arrived=true; }); __bb.render(); const dis2=STEP('stepReview').ariaDis; M.start.salary=true; __bb.render(); const ok3=STEP('stepReview').ariaDis===false;\n      return {ok: dis && part && kept && dis2 && ok3, info:{dis, part, dis2, ok3}}; }"),
  ('Antippen eines gesperrten Schritts hebt den Schritt hervor, der ihn sperrt',
   """()=>{ M.start.sent={}; __bb.saveMonth(M); __bb.render(); STEP('stepPay').click(); const f=document.querySelector('#st-stepTransfers').classList.contains('flash'); return {ok: f && !document.querySelector('#layer .sheet'), info:f}; }"""),
  ('Kette: Schritt 4 antippen, Schritt 3 selbst gesperrt durch «Noch zu verteilen» → Karte leuchtet auf',
   """()=>{ const g=M.items.find(i=>i.id==='generell'); g.amount-=45; __bb.saveMonth(M); __bb.render(); STEP('stepPay').click(); const f=document.querySelector('#avail').classList.contains('flash');
      g.amount+=45; __bb.saveMonth(M); __bb.render(); return {ok:f, info:f}; }"""),
  ('Antippen von «Geld überweisen» bei «Noch zu verteilen» hebt die Karte hervor',
   """()=>{ const g=M.items.find(i=>i.id==='generell'); g.amount-=45; __bb.saveMonth(M); __bb.render(); STEP('stepTransfers').click(); const f=document.querySelector('#avail').classList.contains('flash');
      g.amount+=45; __bb.saveMonth(M); __bb.render(); return {ok:f, info:f}; }"""),
  ('Abweichung beim Rückstellungskonto: erst erledigt, wenn der Ausgleich abgehakt ist',
   """()=>{ M.bills.filter(b=>b.pay!=='auto').forEach(b=>{ b.paid=true; }); const s=__bb.provisionSoll(M); M.start.provision={soll:s, ist:s-50, balanced:true, via:'reserve'}; __bb.saveMonth(M); __bb.render();
      const before=ST().provision, t1=STEP('stepProvision').textContent;
      M.start.provision.fixSent=true; __bb.saveMonth(M); __bb.render(); const after=STEP('stepProvision').querySelector('.step-n').classList.contains('done');
      return {ok: before==='part' && after && t1.includes('ausgleichen'), info:{before, after, t1}}; }"""),
  ('Leere Schritte gelten als erledigt (keine Rechnungen)',
   """()=>{ const keep=M.bills; M.bills=[]; __bb.saveMonth(M); __bb.render();
      const done=[...document.querySelectorAll('.steps .row')].map(r=>r.querySelector('.step-n').classList.contains('done')); M.bills=keep; __bb.saveMonth(M); __bb.render();
      return {ok: done[1] && done[3], info:done}; }"""),
  # Punkt 3: Vorlage während des Starts geändert. Haken bleiben, «!» zeigt die Differenz.
  ('Vorlage nach dem Überweisen +CHF 50 Freizeit: Haken bleiben, «!» CHF 50.00 überweisen',
   """()=>{ M.start.provision=null; M.carryIn=0; __bb.saveTemplate(); M.bills.forEach(b=>{ b.arrived=true; }); SENDALL(); const before=JSON.stringify(M.start.sent);
      window.GEN=__bb.state.plan.items.find(i=>i.id==='generell'); const fz=__bb.state.plan.items.find(i=>i.id==='freizeit'); fz.amount+=50; GEN.amount-=50; __bb.saveTemplate(); __bb.render(); const g=ROW('a_revolut'), t=STEP('stepTransfers').textContent;
      const kept=Object.keys(JSON.parse(before)).every(k=>k in M.start.sent);
      __bb.ACT.stepTransfers({dataset:{id:M.id}}); __bb.ACT.xToggle(document.querySelector('#layer [data-x$=a_revolut]')); const subs=[...document.querySelectorAll('#layer .row.xsub')].map(r=>r.textContent); __bb.ACT.sheetClose();
      const why=subs.some(x=>x.includes('Freizeit') && x.includes('→') && x.includes('50.00')) && subs.some(x=>x.includes('Noch überweisen')) && !subs.some(x=>x.includes('Schon überwiesen'));
      return {ok: why && kept && g.state==='warn' && g.diff===50 && ST().transfers==='warn' && t.includes('CHF 50.00 überweisen') && STEP('stepTransfers').querySelector('.step-n.warn')!==null, info:{g:{state:g.state, diff:g.diff}, t, kept, subs}}; }"""),
  ('Differenz erledigt (Haken bei «!»): Schritt wieder erledigt',
   "()=>{ __bb.ACT.toggleSent({dataset:{month:M.id, acc:'a_revolut'}}); return {ok: ROW('a_revolut').state==='done' && ST().transfers==='done', info:ROW('a_revolut')}; }"),
  ('Vorlage −CHF 100 Freizeit nach dem Überweisen: «!» CHF 100.00 holen',
   """()=>{ const fz=__bb.state.plan.items.find(i=>i.id==='freizeit'); fz.amount-=100; GEN.amount+=100; __bb.saveTemplate(); __bb.render(); const g=ROW('a_revolut'), t=STEP('stepTransfers').textContent;
      fz.amount+=50; GEN.amount-=50; __bb.saveTemplate(); SENDALL(); return {ok: g.diff===-100 && t.includes('CHF 100.00 holen'), info:{diff:g.diff, t}}; }"""),
  ('Konto fällt aus dem Plan, Geld schon überwiesen: «!» ganzer Betrag holen',
   """()=>{ const sent=M.start.sent; const acc=Object.keys(sent).find(k=>sent[k]>0 && k!=='a_rueck' && k!=='a_revolut'); const v=sent[acc]; sent.x_alt=80; const g=ROW('x_alt'); delete sent.x_alt;
      return {ok: g && g.amount===0 && g.diff===-80 && g.state==='warn', info:g}; }"""),
  # Punkt 4: Rechnung nachträglich hinzugefügt.
  ('Rechnung nach dem Bezahlen hinzugefügt: Schritt 4 teilweise «n−1 von n bezahlt»',
   """()=>{ M.bills.filter(b=>b.pay!=='auto').forEach(b=>{ b.paid=true; }); const before=ST().pay; M.bills.push({id:'nach', name:'Zahnarzt', amount:300, pay:'manual', src:'extra', source:'reserve', paid:false, arrived:true, netted:false});
      __bb.render(); const t=STEP('stepPay').textContent, n=__bb.startState(M).pb.length; const after=ST().pay; M.bills=M.bills.filter(b=>b.id!=='nach');
      return {ok: before==='done' && after==='part' && t.includes((n-1)+' von '+n+' bezahlt'), info:{before, after, t}}; }"""),
  ('Neue Rechnung nach dem Prüfen: Schritt 2 teilweise',
   """()=>{ M.bills.push({id:'neu2', item:'x', name:'Neu', amount:10, planned:10, pay:'manual', src:'fix', paid:false}); const r=ST().review; M.bills=M.bills.filter(b=>b.id!=='neu2'); return {ok: r==='part', info:r}; }"""),
  ('Rückstellungskonto geprüft, danach Vorlage geändert: «!» mit neuem Betrag',
   """()=>{ M.start.provision={soll:__bb.provisionSoll(M), ist:__bb.provisionSoll(M), balanced:true}; const ok0=ST().provision==='done';
      const st=__bb.state.plan.items.find(i=>i.id==='steuern'); st.total+=1200; __bb.saveTemplate(); __bb.render(); const t=STEP('stepProvision').textContent, w=ST().provision;
      st.total-=1200; __bb.saveTemplate(); return {ok: ok0 && w==='warn' && t.includes('mehr erwartet'), info:{w, t}}; }"""),
  # Rechnung nicht eingetroffen: Fälligkeit verschieben.
  ('Fitness nicht eingetroffen, Fälligkeit verschoben: Rechnung weg, weniger holen, Geld bleibt auf dem Rückstellungskonto',
   """()=>{ const fb=M.bills.find(b=>b.item==='fitness'); if(!fb) return {ok:false, info:'keine Fitness-Rechnung'}; const t0=__bb.transfersOf(M).find(g=>g.account==='a_rueck').amount, p0=__bb.provisionSoll(M);
      const fit=__bb.state.plan.items.find(i=>i.id==='fitness'); const due0=fit.due; fit.due=(fit.due%12)+1; __bb.saveTemplate();
      const gone=!M.bills.some(b=>b.item==='fitness'), t1=__bb.transfersOf(M).find(g=>g.account==='a_rueck').amount, p1=__bb.provisionSoll(M);
      fit.due=due0; __bb.saveTemplate();
      return {ok: gone && Math.abs((t1-t0)-1270)<0.01 && p1>p0, info:{gone, t0, t1, p0, p1}}; }"""),
  ('Rechnung von Revolut: Konto steht in der Zeile',
   """()=>{ M.bills.push({id:'sky', item:'freizeit', name:'Sky', amount:25, planned:25, pay:'manual', src:'fix', paid:false, arrived:true}); __bb.ACT.stepPay({dataset:{id:M.id}});
      const row=[...document.querySelectorAll('#layer .row')].find(r=>r.textContent.includes('Sky')); const t=row?row.textContent:''; __bb.ACT.sheetClose(); M.bills=M.bills.filter(b=>b.id!=='sky');
      return {ok: t.includes('Revolut'), info:t}; }"""),
  ('Überweisung aufklappen: Unterzeilen zeigen die Zusammensetzung',
   """()=>{ __bb.ACT.stepTransfers({dataset:{id:M.id}}); const btn=document.querySelector('#layer [data-act=xToggle]'); __bb.ACT.xToggle(btn);
      const subs=[...document.querySelectorAll('#layer .row.xsub')].map(r=>r.textContent); __bb.ACT.sheetClose(); return {ok: subs.length>0, info:subs.slice(0,4)}; }"""),
  ('Rückstellungskonto: Zusammensetzung ergibt «So viel sollte drauf sein»',
   """()=>{ const sum=__bb.provisionParts(M).reduce((a,p)=>a+p.v,0); return {ok: Math.abs(sum-__bb.provisionSoll(M))<0.01, info:{sum, soll:__bb.provisionSoll(M)}}; }"""),
  ('Reservenkonto: Zusammensetzung ergibt den erwarteten Stand',
   """()=>{ const sum=__bb.reserveParts(M).reduce((a,p)=>a+p.v,0); return {ok: Math.abs(sum-__bb.reserveSoll(M))<0.01, info:{sum, soll:__bb.reserveSoll(M)}}; }"""),
  ('Alte Daten: Haken «true» wird zum Betrag, «Später» fällt weg, «geprüft» = eingegangen',
   """()=>{ const keep=JSON.stringify({s:M.start, b:M.bills}); M.start.sent={a_revolut:true}; M.start.review=true; M.bills.forEach(b=>{ delete b.arrived; }); const fb=M.bills.find(b=>b.src==='reserve'); if(fb) fb.later=true;
      __bb.normalize(); const ok=typeof M.start.sent.a_revolut==='number' && M.start.sent.a_revolut===ROW('a_revolut').amount && !M.bills.some(b=>b.later) && M.bills.every(b=>b.arrived) && M.start.review===undefined;
      const k=JSON.parse(keep); M.start=k.s; M.bills=k.b; return {ok, info:M.start.sent}; }"""),
]

# Lohnmonat: Der nächste Monat liegt ab dem Start als Entwurf bereit. Today zeigt seine Rechnungen. Start erst nach dem Abschluss.
LOHNMONAT = [
  ('Nächster Monat als Entwurf, solange der aktuelle läuft',
   "()=>{ const c=__bb.curMonth(), n=__bb.nextDraft(); window.C=c; window.N=n; return {ok: c.status==='active' && n && n.status==='draft', info:{c:c&&c.key, n:n&&n.key}}; }"),
  ('Start des nächsten Monats wartet auf den Abschluss',
   "()=>{ const S=__bb.startState(N); __bb.state.view={type:'month', id:N.id}; __bb.render(); const b=document.querySelector('[data-act=stepSalary]');\n      return {ok: !!S.waitPrev && !S.ready && b.ariaDis && S.open.every(x=>!x), info:S.open}; }"),
  ('Vormonat läuft: Antippen eines Schritts zeigt «Zuerst … abschliessen»',
   "()=>{ document.querySelector('[data-act=stepSalary]').click(); const t=(document.querySelector('#toast')||{}).textContent||''; return {ok: t.startsWith('Zuerst ') && t.endsWith(' abschliessen'), info:t}; }"),
  ('Today: Lohn erwartet, «Abschluss starten» jederzeit, Rechnungen des nächsten Monats',
   """()=>{ __bb.state.view=null; __bb.state.tab='today'; __bb.render(); const t=document.querySelector('#main').textContent;
      return {ok: /Nächster Lohn (in \\d+ Tagen|morgen|heute|erwartet)/.test(t) && !!document.querySelector('#main .due-card .chip.run') && !!document.querySelector('[data-act=openMonth]') && t.includes('Abschluss starten') && t.includes('Rechnungen im '+['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'][+N.key.slice(5)-1]) && !t.includes('bezahlt'), info:t.slice(0,300)}; }"""),
  ('Today: Haken = eingetroffen, übernommen in Schritt 2',
   """()=>{ const b=N.bills[0]; document.querySelector('#main [data-act=toggleArrived]').click(); return {ok: b.arrived===true && __bb.startState(N).review!=='open' || N.bills.length===0, info:b}; }"""),
  ('Abschluss-Schritte zeigen Zustände, Schritt 2 erst nach Schritt 1',
   """()=>{ const keep=JSON.stringify(C.close); C.close.rest=null; C.close.reserve=null; __bb.state.view={type:'month', id:C.id}; __bb.render();
      const r=document.querySelector('[data-act=stepReserve]'), dis=r.ariaDis; C.close.rest={essen:0, freizeit:0, kleidung:0, haushalt:0}; __bb.render();
      const done1=document.querySelector('[data-act=stepRest] .step-n.done')!==null, dis2=document.querySelector('[data-act=stepReserve]').ariaDis;
      C.close=JSON.parse(keep); __bb.render(); return {ok: dis && done1 && !dis2, info:{dis, done1, dis2}}; }"""),
  ('Abschluss: Entwurf bekommt den Übertrag, danach Start frei',
   """async ()=>{ C.close.rest={essen:30, freizeit:0, kleidung:0, haushalt:0}; C.close.reserve={account:'a_reserve', soll:1, ist:1, alloc:[]}; __bb.saveMonth(C);
      const p=__bb.ACT.closeMonth({dataset:{id:C.id}}); await new Promise(r=>setTimeout(r,50)); const dt=document.querySelector('.dialog').textContent; document.querySelector('.dialog [data-v=yes]').click(); await p;
      const S=__bb.startState(N); return {ok: C.status==='closed' && N.carryIn===30 && !S.waitPrev && __bb.curMonth()===N && dt.includes('Ist er schon eingegangen?'), info:{carry:N.carryIn, wait:S.waitPrev, dt}}; }"""),
]

async def main():
    res = []
    async with async_playwright() as p:
        b = await p.webkit.launch(); pg = await b.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8797/'); await pg.wait_for_timeout(600)
        await pg.evaluate("()=>window.__resetDemo('history')"); await pg.wait_for_timeout(1200)
        # Gesperrt = disabled oder aria-disabled (gesperrte Schritte reagieren aufs Antippen und zeigen den Grund).
        await pg.evaluate("()=>{ Object.defineProperty(Element.prototype,'ariaDis',{get(){ return !!this.disabled || this.getAttribute('aria-disabled')==='true'; }, configurable:true}); }")
        # Lohnmonat zuerst, mit dem Demo-Stand direkt nach dem Laden (Dezember läuft).
        for name, js in LOHNMONAT:
            try:
                r = await pg.evaluate(js)
                res.append(('OK  ' if r['ok'] else 'FAIL') + ' ' + name + ('' if r['ok'] else '  ' + json.dumps(r['info'], ensure_ascii=False)))
            except Exception as e:
                res.append('FAIL ' + name + '  ' + str(e).splitlines()[0])
        await pg.evaluate("()=>window.__resetDemo('history')"); await pg.wait_for_timeout(1200)
        await pg.evaluate(SETUP); await pg.evaluate(HELP)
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
