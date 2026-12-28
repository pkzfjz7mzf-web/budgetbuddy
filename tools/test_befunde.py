"""Rückfallprüfung zu den Fehlern F2 bis F11 aus dem Audit (docs/designsystem/befunde-start.json). F1: tools/test_sync.py.
Bedient die Testversion mit echten Klicks und Tipps. Aufruf: python3 tools/test_befunde.py"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from audit_capture import *
res = []
def ok(n, c, info=''): res.append(bool(c)); print(('OK  ' if c else 'FAIL')+' '+n+(' '+str(info) if info != '' and not c else ''))
sub = lambda s, a: s.p.evaluate("a=>document.querySelector('#st-'+a+' .main').innerText.replace(/\\n+/g,' | ')", a)
row = lambda s, t: next(x for x in s.p.evaluate("()=>[...document.querySelectorAll('#layer .row.split')].map(e=>e.innerText.replace(/\\n+/g,' ')+' '+e.querySelector('[role=checkbox]').getAttribute('aria-checked'))") if t in x)
tap = lambda s, l: (lambda r: (s.p.touchscreen if s.device != 'mac' else s.p.mouse).__getattribute__('tap' if s.device != 'mac' else 'click')(r['x']+r['width']/2, r['y']+r['height']/2))(l.bounding_box())
layer = lambda s: s.p.locator('#layer .sheet').count()
dlg = lambda s: s.p.locator('.dialog').count()
def f2(s):
    s.js("()=>{ window.X=__bb.curMonth(); __bb.state.view={type:'month',id:X.id}; __bb.render(); __bb.ACT.addBill({dataset:{id:X.id}}); }")
    s.fill('#layer input[data-f=name]', 'Jacke'); s.fill('#layer input[data-f=amount]', '200'); s.p.locator('#layer .chipbtn', has_text='Kleidung').click(); s.act('sheetDone'); s.js(CLOSE)
    s.act('stepRest'); s.act('sheetDone'); ok('F2 Budget im Minus: Restbeträge mit CHF 0.00 gespeichert', not layer(s) and s.p.evaluate("()=>X.close.rest.kleidung")==0)
    s.act('stepRest'); s.fill('#layer input[data-f=kleidung]', '5'); s.act('sheetDone'); ok('F2 Rest über CHF 0.00 bleibt abgelehnt', layer(s)); s.js(CLOSE)
    s.act('stepReserve'); s.act('rcConfirm'); s.act('closeMonth'); s.click('.dialog [data-v=yes]'); ok('F2 Monat lässt sich abschliessen', s.p.evaluate("()=>X.status")=='closed')
def plan(s, d): s.js("()=>{ M.items.find(i=>i.id==='freizeit').amount+=%d; M.items.find(i=>i.id==='generell').amount-=%d; __bb.saveMonth(M); __bb.render(); }" % (d, d))
def f3(s):
    ready(s); plan(s, 50); s.act('stepTransfers'); b = s.p.locator('#layer [data-act=toggleSent][data-acc=a_revolut]'); v = row(s, 'Revolut')
    b.click(); s.p.wait_for_timeout(200); ok('F3 «!» angetippt: erledigt', "1'260.00 true" in row(s, 'Revolut'), row(s, 'Revolut')); b.click(); s.p.wait_for_timeout(200); ok('F3 zweiter Tipp: wieder «!» mit CHF 50.00', row(s, 'Revolut')==v and '50.00' in v, row(s, 'Revolut'))
    s.act('sentAll'); s.js(CLOSE); s.act('stepTransfers'); b.click(); s.p.wait_for_timeout(200); ok('F3 nach «Alle als überwiesen»: zurück zum «!»', row(s, 'Revolut')==v)
    n = s.p.locator('#layer [data-act=toggleSent][data-acc=a_3a]'); n.click(); s.p.wait_for_timeout(200); ok('F3 normaler Haken: weiterhin ganz zurücknehmbar', '588.00 false' in row(s, 'Säule 3a'))
    s.js(CLOSE); plan(s, -50); ok('F3 Plan wieder wie vorher: kein «!»', '!' not in s.p.evaluate("()=>document.querySelector('#st-stepTransfers').innerText"))
def f4(s):
    s.start_draft(); s.p.wait_for_timeout(500); w = lambda: s.p.evaluate("()=>{const r=document.querySelector('#sync').getBoundingClientRect();return [r.width,r.right<=innerWidth,document.documentElement.scrollWidth<=innerWidth]}")
    if s.device == 'iphone': ok('F4 iPhone: im Normalfall keine Anzeige', w()[0]==0)
    s.js("()=>{ window.F=__bb.DB.sb.from; __bb.DB.sb.from=()=>{ throw new Error('x') }; }"); salary(s); s.p.wait_for_timeout(900); r = w(); ok('F4 '+s.device+': «Nicht gespeichert» sichtbar', r[0]>100 and r[1] and r[2], r); s.shot('f4')
    s.js("()=>{ __bb.DB.sb.from=F; __bb.DB.flush(); }"); s.p.wait_for_timeout(1200); ok('F4 '+s.device+': verschwindet nach dem Speichern', s.p.evaluate("()=>!__bb.DB.err && __bb.DB.pending.size===0") and (s.device!='iphone' or w()[0]==0))
def f5(s):
    s.start_draft(); salary(s); s.click('#main [data-act=editPos][data-item=kk]'); s.fill('#layer input[data-f=amount]', '440'); s.act('sheetDone'); s.click('.dialog [data-v=month]')
    a = s.p.evaluate("()=>__bb.available(M.items,M.carryIn)"); s.act('stepReview'); s.p.locator('#layer [data-act=reviewBill]', has_text='Krankenkasse').click(); s.p.wait_for_timeout(300); t = s.p.inner_text('#layer'); s.act('sheetDone')
    ok('F5 Rechnung übernimmt CHF 440.00, keine zweite Frage', 'Geplant: CHF 440.00' in t and 'Rechnungen prüfen' in s.p.inner_text('#layer'), t[:200]); ok('F5 Notgroschen bleibt CHF 200, nichts Unerklärtes auf dem Lohnkonto', s.p.evaluate("()=>[__bb.transfersOf(M).find(g=>g.account==='a_reserve').amount, __bb.salaryAfter(M)]")==[200, a])
def f6(s):
    ready(s); pay(s); soll = s.p.evaluate("()=>__bb.provisionSoll(M)"); res0 = s.p.evaluate("()=>__bb.reserveSoll(M)"); R = lambda: s.p.evaluate("()=>__bb.reserveSoll(M)")
    def enter(v): s.act('rcEdit'); s.fill('#layer input[data-f=ist]', '%.2f' % v)
    s.act('stepProvision'); enter(soll-50); s.click('#layer .chipbtn', 0); s.act('rcSave'); s.act('provFixSent'); s.js(CLOSE); t = sub(s, 'stepProvision')
    s.act('stepProvision'); s.act('rcEdit'); s.act('rcSave'); s.js(CLOSE); ok('F6 gleicher Stand nochmals gesichert: Haken bleibt', sub(s, 'stepProvision')==t and 'ausgeglichen' in t, sub(s, 'stepProvision'))
    s.act('stepProvision'); enter(soll); s.act('rcSave'); s.js(CLOSE); ok('F6 neuer, richtiger Stand: geprüft, Notgroschen CHF 50 tiefer erwartet', 'geprüft' in sub(s, 'stepProvision') and abs(R()-(res0-50))<.01, (sub(s, 'stepProvision'), R(), res0))
    s.act('stepProvision'); enter(soll-20); s.click('#layer .chipbtn', 0); s.act('rcSave'); ok('F6 zweite Abweichung: beide Ausgleiche zählen', abs(R()-(res0-70))<.01, R()); s.act('provFixSent'); s.js(CLOSE); ok('F6 danach wieder erledigt', 'CHF 20.00 ausgeglichen' in sub(s, 'stepProvision') and s.p.evaluate("()=>__bb.startState(M).ready"))
def f6b(s):
    ready(s); pay(s); soll = s.p.evaluate("()=>__bb.provisionSoll(M)"); res0 = s.p.evaluate("()=>__bb.reserveSoll(M)")
    s.act('stepProvision'); s.act('rcEdit'); s.fill('#layer input[data-f=ist]', '%.2f' % (soll-50)); s.click('#layer .chipbtn', 0); s.act('rcSave'); s.act('rcEdit'); s.fill('#layer input[data-f=ist]', '%.2f' % soll); s.act('rcSave'); s.js(CLOSE)
    ok('F6 Tippfehler ohne abgehakten Ausgleich: spurlos korrigiert', 'geprüft' in sub(s, 'stepProvision') and abs(s.p.evaluate("()=>__bb.reserveSoll(M)")-res0)<.01)
def f7(s):
    ready(s); pay(s); s.act('stepProvision'); s.act('rcEdit'); sel = lambda: s.p.evaluate("()=>[...document.querySelectorAll('#layer .chipbtn[aria-checked=true]')].map(e=>e.textContent)")
    s.fill('#layer input[data-f=ist]', '41280'); a = sel(); s.fill('#layer input[data-f=ist]', '4078'); ok('F7 Tippfehler korrigiert: nichts vorgewählt', a==['Notgroschen'] and sel()==[], (a, sel())); s.act('rcSave'); ok('F7 ohne Wahl geht es nicht weiter', 'Wähle, woher' in s.p.inner_text('#layer'))
    s.p.locator('#layer .chipbtn', has_text='Freizeit').click(); s.p.wait_for_timeout(200); s.fill('#layer input[data-f=ist]', '4079'); ok('F7 eigene Wahl bleibt beim Weitertippen', sel()==['Freizeit']); s.js(CLOSE)
    s.act('stepReview'); s.p.locator('#layer [data-act=reviewBill]', has_text='Fitness').click(); s.p.wait_for_timeout(300); s.fill('#layer input[data-f=amount]', '1300'); s.click('#layer .chipbtn', 0); s.fill('#layer input[data-f=amount]', '1200'); ok('F7 gleich bei der Rechnung', sel()==[], sel())
def f8(s):
    s.start_draft(); s.click('#main [data-act=editPos][data-item=essen]'); i = s.p.locator('#layer input[data-f=amount]'); i.click(); i.fill('700+45'); s.p.wait_for_timeout(200); b = s.p.locator('#layer [data-act=sheetDone]'); tap(s, b); s.p.wait_for_timeout(400)
    ok('F8 '+s.device+': «700+45», erster Tipp auf Sichern wirkt', dlg(s)==1 and "CHF 745.00" in s.p.inner_text('.dialog')); s.click('.dialog [data-v=month]') if dlg(s) else None; ok('F8 '+s.device+': CHF 745 gespeichert', s.p.evaluate("()=>M.items.find(i=>i.id==='essen').amount")==745)
    salary(s); s.act('stepReview'); s.p.locator('#layer [data-act=reviewBill]', has_text='Fitness').click(); s.p.wait_for_timeout(300); i = s.p.locator('#layer input[data-f=amount]'); i.click(); i.fill('1270+50'); s.p.wait_for_timeout(200); tap(s, s.p.locator('#layer .chipbtn').first); s.p.wait_for_timeout(400)
    ok('F8 '+s.device+': erster Tipp auf eine Auswahl wirkt, Feld zeigt das Ergebnis', s.p.locator('#layer .chipbtn').first.get_attribute('aria-checked')=='true' and s.p.locator('#layer input[data-f=amount]').input_value().replace("'", '')=='1320.00', s.p.locator('#layer input[data-f=amount]').input_value())
    i = s.p.locator('#layer input[data-f=amount]'); i.click(); i.fill('1270+10'); s.p.keyboard.press('Tab'); s.p.wait_for_timeout(200); ok('F8 '+s.device+': mit Tab verlassen zeigt das Ergebnis', s.p.locator('#layer input[data-f=amount]').input_value().replace("'", '')=='1280.00')
HIT = "q=>{const b=document.querySelector(q),r=b.getBoundingClientRect();return [.1,.3,.5,.7,.9].every(f=>b.contains(document.elementFromPoint(r.x+r.width*f,r.y+r.height/2)))}"
FREE = "q=>{const t=document.querySelector('#toast'); if(!t||t.hidden) return true; const a=t.getBoundingClientRect(); return [...document.querySelectorAll(q)].every(e=>{const b=e.getBoundingClientRect();return a.right<=b.left||a.left>=b.right||a.bottom<=b.top||a.top>=b.bottom})}"
def f9(s):
    s.js(DRAFT); s.act('closeMonth'); s.click('.dialog [data-v=yes]'); s.p.wait_for_timeout(100); ok('F9 '+s.device+': Meldung erscheint', s.p.is_visible('#toast')); s.js("()=>{ window.M=Object.values(__bb.state.months).find(m=>m.status==='draft'); }")
    s.p.locator('#st-stepSalary').click(); s.p.wait_for_timeout(150); ok('F9 '+s.device+': «Betrag bestätigen» sofort frei', s.p.evaluate(HIT, '[data-act=rcConfirm]') and not s.p.is_visible('#toast')); tap(s, s.p.locator('[data-act=rcConfirm]')); s.p.wait_for_timeout(300); ok('F9 '+s.device+': erster Tipp wirkt', s.p.evaluate("()=>M.start.salary===true"))
    s.act('stepReview'); s.p.locator('#layer [data-act=reviewBill]', has_text='Fitness').click(); s.p.wait_for_timeout(300); s.act('dueMove'); s.click('#layer .chipbtn', 1); s.act('sheetDone'); s.p.wait_for_timeout(200)
    ok('F9 '+s.device+': Meldung nach dem Verschieben sichtbar und neben allen Buttons', s.p.is_visible('#toast') and s.p.evaluate(FREE, '#layer button')); s.shot('f9')
def f10(s):
    s.start_draft(); s.click('#main [data-act=editPos][data-item=generell]'); s.fill('#layer input[data-f=amount]', '563.17'); s.act('sheetDone'); s.p.keyboard.press('Escape'); s.p.wait_for_timeout(300); ok('F10 Escape schliesst nur die Rückfrage', dlg(s)==0 and layer(s)==1 and s.p.evaluate("()=>M.items.find(i=>i.id==='generell').amount")!=563.17)
    s.p.keyboard.press('Escape'); s.p.wait_for_timeout(300); ok('F10 nochmals Escape schliesst das Sheet', layer(s)==0); s.act('stepSalary'); s.act('rcConfirm'); s.act('stepReview'); s.p.locator('#layer [data-act=reviewBill]', has_text='Fitness').click(); s.p.wait_for_timeout(300); s.p.keyboard.press('Escape'); s.p.wait_for_timeout(300); ok('F10 Escape geht aus der Rechnung eine Ebene zurück', layer(s)==1 and 'Rechnungen prüfen' in s.p.inner_text('#layer h2'))
def f11(s):
    s.start_draft(); W = "()=>[...document.querySelectorAll('.steps .t')].map(e=>e.clientWidth>=e.scrollWidth&&e.clientWidth>60)"; w0 = s.p.evaluate("()=>document.querySelector('.grid2').clientWidth")
    s.act('toggleSidebar'); ok('F11 iPhone: Monat behält seine Breite', s.p.evaluate("()=>document.querySelector('.grid2').clientWidth")==w0 and all(s.p.evaluate(W)) and s.p.evaluate("()=>document.documentElement.scrollWidth<=innerWidth")); s.shot('f11')
    s.p.touchscreen.tap(370, 500); s.p.wait_for_timeout(300); ok('F11 Tipp daneben schliesst sie', not s.p.is_visible('#sidebar')); s.act('toggleSidebar'); s.p.locator('#sidebar .sb-month').nth(1).click(); s.p.wait_for_timeout(300); ok('F11 Monat gewählt: geöffnet, Leiste zu', not s.p.is_visible('#sidebar') and 'Januar' in s.p.inner_text('.page-title'), s.p.inner_text('.page-title'))
    s.act('toggleSidebar'); s.p.reload(); s.p.wait_for_timeout(1500); ok('F11 beim nächsten Öffnen zu', not s.p.is_visible('#sidebar'))
def f11i(s):
    s.start_draft(); s.act('toggleSidebar'); ok('F11 iPad: Seitenleiste wie bisher neben dem Inhalt', s.p.evaluate("()=>document.querySelector('#main').getBoundingClientRect().left>=279")); s.p.locator('#sidebar .sb-month').nth(1).click(); s.p.wait_for_timeout(200); ok('F11 iPad: bleibt beim Navigieren offen', s.p.is_visible('#sidebar') and not s.p.is_visible('.sb-scrim'))
def hauptablauf(s):
    """Abschluss nur über die Oberfläche: Essen hat nicht gereicht, CHF 80 vom Reservenkonto geholt, bei Kleidung CHF 30 übrig."""
    s.p.evaluate("()=>{ window.X=__bb.curMonth(); }"); s.p.locator('.tabbar [data-tab=today]').click(); s.act('openMonth')
    T = lambda q: s.p.evaluate("q=>{const e=document.querySelector(q);return e?e.innerText.replace(/\\n+/g,' '):''}", q)
    KONTO = "#main [data-act=xToggle][data-x^=res-]"
    vor = T(KONTO); s.act('stepRest'); s.fill('#layer input[data-f=kleidung]', '30'); s.act('sheetDone')
    s.act('stepReserve'); soll = T('.expect .big'); s.act('rcConfirm'); ok('Reservenkonto bestätigt: erwarteter Stand bleibt '+soll, soll in vor and T(KONTO)==vor, (vor, T(KONTO)))
    s.click(KONTO); teile = [x.replace('\u2212','-') for x in s.p.evaluate("()=>[...document.querySelectorAll('.side .xsub .v')].map(e=>e.innerText)")]; n = [float(x.replace('CHF','').replace("'",'').replace(' ','').replace('\u00a0','')) for x in teile]; ok('Aufgeklappt ergeben die Zeilen den erwarteten Stand', abs(sum(n)-float(soll.replace('CHF','').replace("'",'').strip()))<.01, (teile, soll))
    s.act('stepReserve'); ok('Schritt nochmals geöffnet: gleicher Betrag', T('.expect .big')==soll, T('.expect .big'))
    s.act('rcEdit'); s.fill('#layer input[data-f=ist]', '%.2f' % (float(soll.replace('CHF','').replace("'",'').strip())-80)); s.p.locator('#layer .chipbtn', has_text='Essen').click(); s.act('rcSave'); ok('CHF 80 entnommen, Essen zugeordnet', 'CHF 80.00 entnommen · Essen' in T('#st-stepReserve'), T('#st-stepReserve'))
    s.act('stepReserve'); ok('Nochmals geöffnet: weiterhin CHF 80 weniger als erwartet', 'CHF 80.00 weniger' in T('#layer') and soll in T('#layer'), T('#layer')[:200]); s.act('sheetClose')
    s.act('closeMonth'); s.click('.dialog [data-v=yes]'); r = s.p.evaluate("()=>{const c=X.close,n=Object.values(__bb.state.months).find(m=>m.status==='draft');return [X.status,r2(c.reserve.soll-c.reserve.ist),c.reserve.alloc[0].to,n.carryIn,r2(__bb.reserveSoll(n)-c.reserve.ist)]; function r2(x){return Math.round(x*100)/100}}")
    ok('Abgeschlossen, CHF 30 Übertrag, nächster Monat rechnet ab dem geprüften Stand plus CHF 200 Sparen', r==['closed', 80, 'Essen', 30, 200], r)
if __name__ == '__main__':
    out = '/home/claude/pilot-15' if pathlib.Path('/home/claude').exists() else '/tmp/pilot-15'
    for dev, fs in (('iphone', (hauptablauf, f2, f3, f4, f5, f6, f6b, f7, f8, f9, f11)), ('ipad', (hauptablauf, f4, f8, f9, f11i)), ('mac', (f4, f8, f9, f10))):
        for f in fs:
            with session(dev, out) as s:
                try: f(s)
                except Exception as e: ok(f.__name__+' '+dev+' abgebrochen', False, str(e).split('\n')[0][:200])
                if s.errors: ok(f.__name__+' JavaScript-Fehler', False, s.errors)
    print('ALLES OK (%d Prüfungen)' % len(res) if all(res) else 'FEHLER: %d von %d' % (res.count(False), len(res))); sys.exit(0 if all(res) else 1)
