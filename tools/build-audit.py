"""Baut die kommentierbare Audit-Seite (Artefakt). Das Ergebnis ist ein Abbild, nie von Hand ändern.

Inhalt: docs/designsystem/befunde-start.json. Farben: aus index.html. Bilder: Ordner aus tools/audit_capture.py.
Jeder Befund hat eine feste id (F1, V1, G1, Z1 …), weil Kommentare daran hängen: ids nie neu vergeben.
Aufruf: python3 tools/build-audit.py <aufnahme-ordner> <ziel-ordner>
"""
import html, json, pathlib, re, sys
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
shots, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); (out/'img').mkdir(parents=True, exist_ok=True)
D = json.loads((ROOT/'docs/designsystem/befunde-start.json').read_text(encoding='utf-8'))
src = (ROOT/'index.html').read_text(encoding='utf-8'); css = src[src.index('<style>')+7:]
tokens = css[css.index(':root{'):css.index('*,*::before')]
e = html.escape
ids = [b['id'] for b in D['befunde']]; assert len(ids) == len(set(ids)), 'ids doppelt'
def bild(b):
    n = b.get('bild')
    if not n: return ''
    im = Image.open(shots/'iphone'/(n+'.png')).convert('RGB'); lang = b.get('lang')
    im = im.resize((round(im.width*(.32 if lang else .72)), round(im.height*(.32 if lang else .72))), Image.LANCZOS)
    im.save(out/'img'/(n+'.jpg'), quality=82)
    return '<img src="img/%s.jpg" width="%d" height="%d" alt="iPhone: %s"%s>' % (n, im.width, im.height, e(b['titel']), ' class="lang"' if lang else '')
S = {4:'sofort beheben', 3:'gross', 2:'klein', 1:'kosmetisch'}
def befund(b):
    img = bild(b); n = len([q for q in b['quellen'] if q != 'Aufnahme'])
    meta = [b['geraet'], '%d Prüfer unabhängig' % n if n > 1 else '', b['geprueft']]
    rows = [('Folge', b['folge']), ('Grund heute', b['grund']), ('Dagegen', b['dagegen']), ('Richtung', b['richtung'])]
    return ('<article class="b%s" id="%s"><div><p class="m"><b class="s s%d">%d · %s</b>%s</p><h3>%s %s</h3><p>%s</p><dl>%s</dl><p class="q">%s</p></div>%s</article>'
      % (' mit' if img else '', b['id'], b['schwere'], b['schwere'], S[b['schwere']], '<span class="u">'+e(b['urteil'])+'</span>' if b.get('urteil') else '', b['id'], e(b['titel']), e(b['was']),
         ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (k, e(v)) for k, v in rows if v), e(' · '.join(x for x in meta if x)), img))
def teil(art, ident, titel, text):
    l = sorted([b for b in D['befunde'] if b['art'] == art], key=lambda b: -b['schwere'])
    return '<section id="%s"><h2>%s</h2><p class="l">%s</p>%s</section>' % (ident, titel, text, ''.join(map(befund, l)))
B = D['befunde']; cnt = {s: sum(b['schwere'] == s for b in B) for s in S}; fehler = sum(b['art'] == 'fehler' for b in B)
stufen = ''.join('<li><span>%d · %s</span><i style="width:%.0f%%" class="s%d"></i><b>%d</b></li>' % (s, S[s], 72*cnt[s]/max(cnt.values()), s, cnt[s]) for s in (4,3,2,1))
page = '''<!DOCTYPE html>
<html lang="de-CH"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BudgetBuddy UX-Audit</title>
<meta name="claude:search" content="UX-Audit des Ablaufs «Monat starten» der Budget-App BudgetBuddy. Zeigt geprüfte Befunde mit Beleg, Schweregrad, heutigem Grund und Gegenargument, dazu eine Beurteilung jeder Auswahlsituation und offene Entscheide. Jeder Befund ist einzeln kommentierbar. Auch heuristische Evaluation oder Usability-Bericht genannt.">
<style>
'''+tokens+'''
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 var(--f);overflow-x:clip;-webkit-text-size-adjust:100%}
main{max-width:1000px;margin:0 auto;padding:40px 16px 96px}
h1{margin:0 0 14px;font-size:clamp(32px,7vw,48px);line-height:1.06;letter-spacing:-.025em;max-width:18ch;text-wrap:balance}
h2{margin:0 0 6px;font-size:28px;line-height:1.15;letter-spacing:-.02em}h3{margin:4px 0 6px;font-size:19px;line-height:1.3}
p{margin:0 0 10px;max-width:68ch}.lead{font-size:19px}.l,.q,.m{color:var(--muted)}.q{font-size:14px;margin:12px 0 0}
section{padding-top:64px}nav{display:flex;gap:8px;overflow-x:auto;margin:24px 0 0;padding-bottom:6px}
nav a{flex:none;display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:22px;background:var(--surface);color:var(--fg);font-size:15px;font-weight:600;text-decoration:none}
a{color:var(--accent)}
.b,.e,.w{margin:12px 0 0;padding:20px;border-radius:var(--r-l);background:var(--surface)}
.b.mit{display:grid;gap:20px}.b img{display:block;width:100%;max-width:260px;height:auto;border-radius:16px;border:1px solid var(--line)}.b img.lang{max-width:150px}
@media(min-width:760px){.b.mit{grid-template-columns:minmax(0,1fr) 240px;gap:32px}.b img{justify-self:end}}
.m{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px;font-size:14px}
.s,.u{padding:3px 10px;border-radius:12px;font-weight:600}.u{background:var(--sunken);color:var(--fg)}
.s4{background:var(--bad);color:#fff}.s3{background:var(--warn);color:#fff}.s2{background:var(--sunken);color:var(--fg)}.s1{background:var(--raised);color:var(--muted)}
:root[data-theme=dark] .s4,:root[data-theme=dark] .s3{color:#000}@media(prefers-color-scheme:dark){:root:not([data-theme=light]) .s4,:root:not([data-theme=light]) .s3{color:#000}}
dl{margin:12px 0 0;display:grid;gap:8px}dl div{display:grid;grid-template-columns:104px minmax(0,1fr);gap:12px}dt{color:var(--muted);font-size:15px}dd{margin:0}
.st{list-style:none;margin:28px 0 0;padding:0;display:grid;gap:8px;max-width:640px}.st li{display:grid;grid-template-columns:138px minmax(0,1fr);align-items:center;position:relative;gap:10px;font-size:15px}
.st i{height:28px;border-radius:8px;min-width:6px}.st .s2{background:var(--faint)}.st .s1{background:var(--line-strong)}.st b{position:absolute;right:0}
ul{padding-left:20px;max-width:68ch}li{margin:0 0 6px}
@media(max-width:480px){dl div{grid-template-columns:minmax(0,1fr);gap:0}}
</style></head><body><main>
<header><h1>Der Ablauf trägt, aber '''+str(fehler)+''' Fehler stecken darin</h1>
<p class="lead">Probelauf mit «Monat starten». Vier getrennte Prüfer fanden zusammen 64 Punkte, zusammengefasst sind es '''+str(len(B))+'''. Zwei davon solltest du vor dem nächsten Start kennen: '''+'<a href="#F1">F1</a> und <a href="#F2">F2</a>'+'''.</p>
<p class="l">Stand '''+D['stand']+''', Version '''+D['version']+''', Demo-Daten. Nichts ist geändert, alles unter «Richtung» ist ein Vorschlag. Kommentiere direkt am Element.</p>
<ul class="st" aria-label="Befunde nach Schweregrad">'''+stufen+'''</ul>
<nav aria-label="Abschnitte"><a href="#entscheide">Entscheide</a><a href="#fehler">Fehler</a><a href="#ablauf">Ablauf</a><a href="#auswahl">Auswahl</a><a href="#einheit">Gleiches gleich</a><a href="#zugang">Lesbarkeit und Bedienung</a><a href="#gut">Gut gelöst</a><a href="#verworfen">Verworfen</a><a href="#grenzen">Grenzen</a></nav></header>
<section id="entscheide"><h2>Was du entscheiden musst</h2>'''+''.join('<div class="e" id="%s"><h3>%s</h3><p>%s</p></div>' % (x['id'], e(x['frage']), e(x['empfehlung'])) for x in D['entscheide'])+'''</section>
'''+teil('fehler','fehler','Fehler','Die App verhält sich hier falsch, unabhängig vom Designsystem.')+teil('ablauf','ablauf','Ablauf','Hier funktioniert die App wie gebaut, aber der Ablauf lässt dich im Stich.')+'''
<section id="auswahl"><h2>Auswahl: nach Situation beurteilt</h2><p class="l">Jede Art der Auswahl hat ihren Platz. Massgebend ist, was du an dieser Stelle entscheidest.</p>'''+''.join('<div class="w" id="%s"><p class="m"><span class="u">%s</span></p><h3>%s</h3><dl><div><dt>Wo</dt><dd>%s</dd></div><div><dt>Situation</dt><dd>%s</dd></div><div><dt>Heute</dt><dd>%s</dd></div><div><dt>Beurteilung</dt><dd>%s</dd></div></dl></div>' % (x['id'], e(x['urteil']), e(x['situation']), e(x['wo']), e(x['lage']), e(x['heute']), e(x['grund'])) for x in D['auswahl'])+'''
<p class="q">Grundlagen: <a href="https://www.sap.com/design-system/fiori-design-android/v26-4/components/input-and-selection/chips/usage">SAP Fiori zu Chips</a> (kurze Texte, höchstens acht), <a href="https://nngroup.com/articles/dropdown-list">NN/g zu Auswahlfeldern</a>, <a href="https://developer.apple.com/design/human-interface-guidelines/pop-up-buttons.md">Apple zu Pop-up-Buttons</a>. Apple äussert sich auf den gelesenen Seiten nicht zu Chips.</p></section>
'''+teil('einheit','einheit','Gleiches gleich, Verschiedenes verschieden','Hier fehlt ein Grund für den Unterschied, oder ein nötiger Unterschied ist nicht sichtbar.')+teil('zugang','zugang','Lesbarkeit und Bedienung','Gemessen an WCAG 2.2 AA und den Vorgaben von Apple.')+'''
<section id="gut"><h2>Gut gelöst, so behalten</h2><ul>'''+''.join('<li id="gut-%d">%s</li>' % (i+1, e(x)) for i, x in enumerate(D['gut']))+'''</ul></section>
<section id="verworfen"><h2>Geprüft und verworfen</h2>'''+''.join('<div class="e" id="X%d"><h3>%s</h3><p>%s</p><p class="q">%s</p></div>' % (i+1, e(x['titel']), e(x['grund']), 'Aus dem ersten Audit' if 'Audit' in x['quelle'] else 'Befund eines Prüfers') for i, x in enumerate(D['verworfen']))+'''</section>
<section id="grenzen"><h2>Was diese Prüfung nicht leistet</h2><ul>'''+''.join('<li>%s</li>' % e(x) for x in D['grenzen'])+'''</ul></section>
</main></body></html>'''
(out/'index.html').write_text(page, encoding='utf-8')
print('Audit geschrieben:', out/'index.html', len(B), 'Befunde,', cnt, [p.name for p in sorted((out/'img').iterdir())])
