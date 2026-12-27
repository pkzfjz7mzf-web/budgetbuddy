# UX-Audit: Rahmen und Methode

**Stand: 27.12.2026, Rahmen von Aaron bestätigt.** Als Erstes ein Probelauf nur mit «Monat starten». Die vier Durchgänge machen getrennte Prüfer (Agenten), die weder das erste Audit noch die Befunde der anderen kennen.
Ersetzt die Beurteilungen in `audit.html`. Von dort werden nur die Messwerte übernommen (Kontrast, Abstände, Antippflächen), und auch die erst nach erneuter Messung.

## 1. Grundsatz (Aaron, 27.12.2026)
- Jeder Unterschied hat einen ausdrücklichen Grund. Das Ziel ist nicht, möglichst wenige Komponenten zu haben.
- Gleiches in gleicher Situation wird gleich gelöst.
- Wo es einen Standard gibt, gilt er. Eine Abweichung braucht einen Grund.
- Was heute da ist, hat vermutlich einen Grund. Der wird zuerst gesucht, bevor etwas geändert wird.

## 2. Nutzung
- Ein Nutzer: Aaron. Er kennt Budgetieren und die App gut.
- Geräte: iPad (Home-Bildschirm), iPhone, MacBook (Browser).
- Rhythmus: Today zwischendurch, Start und Abschluss einmal im Monat.
- Folge für die Beurteilung: Start und Abschluss müssen auch nach vier Wochen Pause ohne Nachdenken gehen. Today muss auf einen Blick stimmen.

## 3. Aufgaben
| Aufgabe | Schwierige Fälle |
|---|---|
| Monat starten (Probelauf) | Übertrag, Rechnung höher oder tiefer, Rechnung nicht eingegangen, Steuern CHF 10'000 bei CHF 5'800 Lohn, Plan nach dem Überweisen geändert, Rückstellungskonto zu tief, Unterbruch nach Schritt 3 |
| Today nutzen | Rechnung eingegangen, mehrere Rechnungen, keine Rechnung |
| Position ändern | nur diesen Monat, auch Vorlage, Teilbetrag auf anderem Konto |
| Monat abschliessen | Restbetrag, Reservenkonto weicht ab, Abschluss vor dem Lohntag |
| Einrichtung | leerer Start, Funktion auf anderes Konto legen |

## 4. Massstäbe
1. Geld und Daten: Kein Fehler darf unbemerkt zu falschen Beträgen führen.
2. Barrierefreiheit: WCAG 2.2, Stufen A und AA. Antippflächen nach Apple mindestens 44 × 44 Punkte (WCAG AA verlangt nur 24 × 24).
3. Plattform: Apple Human Interface Guidelines für die jeweilige Komponente.
4. Bedienbarkeit: die 10 Heuristiken von Nielsen (Systemstatus sichtbar, Sprache des Nutzers, Kontrolle, Konsistenz, Fehler vermeiden, erkennen statt erinnern, Effizienz, Reduktion, Fehler beheben, Hilfe).
5. Aarons Regeln in `CLAUDE.md` und `docs/WORDING.md`.

Widersprechen sich 1 bis 5, wird das als offener Entscheid gezeigt und nicht still aufgelöst.

## 5. Vier getrennte Durchgänge
Jeder Durchgang hat einen eigenen Blickwinkel und notiert seine Befunde, ohne die der anderen zu kennen.
| Durchgang | Leitfrage |
|---|---|
| A Aufgabe | Pro Schritt: Weiss ich, was zu tun ist? Sehe ich, wo? Verstehe ich die Beschriftung? Erkenne ich danach, dass es geklappt hat? |
| B Heuristiken | Zweimal durch: zuerst Überblick, dann Element für Element |
| C Plattform und Barrierefreiheit | Messen statt schätzen, gegen Apple und WCAG |
| D Über alle Bildschirme | Gleiche Situation, gleiche Lösung? Gleiches Aussehen, gleiche Bedeutung? |

## 6. Inventar nach Situation
Nicht nach Aussehen sortiert, sondern danach, was Aaron dort tut. Pro Stelle:
- Zweck: Was entscheidet oder erledigt Aaron hier?
- Umfang: Anzahl Optionen heute und möglich, Länge der Texte
- Folgen: Bewegt es Geld? Ist es umkehrbar? Braucht die Folge eine Erklärung?
- Häufigkeit, und ob meist derselbe Wert stimmt
- Vergleich: Muss man alle Optionen gleichzeitig sehen?
- Heutige Lösung und ihr Grund, mit Beleg aus Verlauf oder Kommentaren, sonst «kein Grund gefunden»

Zwei Situationen gelten als gleich, wenn Zweck, Umfang, Folgen und Vergleichsbedarf gleich sind.

## 7. Befund
Jeder Befund enthält: Ort und Gerät, Beleg (Bild oder Messwert), verletzter Massstab, Folge für Aaron, Schweregrad.

Schweregrad aus Häufigkeit, Auswirkung und Dauerhaftigkeit: 0 kein Problem, 1 kosmetisch, 2 klein, 3 gross, 4 muss sofort behoben werden.

**Gegenprüfung, bevor ein Befund zählt:**
1. In der laufenden App nachgestellt?
2. Was spricht dafür, dass es so richtig ist?
3. Ist es eine übliche Konvention, die nur ungewohnt aussieht?
4. Steht der Massstab wirklich so in der Quelle?

Verworfene Befunde bleiben mit Grund in der Liste.

## 8. Urteil und Entscheid
Urteile: **behalten** (Grund trägt) · **Grund fehlt** · **angleichen** (gleiche Situation, ungleiche Lösung) · **trennen** (gleiches Aussehen, verschiedene Bedeutung) · **ergänzen** (es fehlt etwas).

Entscheid pro Komponente: Situation, geprüfte Alternativen, Wahl, Grund mit Quelle, wann nicht verwenden. Claude empfiehlt, Aaron entscheidet. Die Entscheide sind die Grundlage des Designsystems.

## 9. Grenzen
- Eine Prüfung durch Fachleute oder KI ersetzt keine Beobachtung echter Nutzung.
- KI übersieht in Studien vor allem Widersprüche über mehrere Bildschirme und meldet übliche Muster als Fehler. Darum Durchgang D und die Gegenprüfung. Die Studien prüften ältere Modelle.
- VoiceOver und die Darstellung auf echten Geräten sind hier nicht prüfbar.

## Quellen
- Heuristische Prüfung: https://nngroup.com/articles/how-to-conduct-a-heuristic-evaluation/
- Heuristiken: https://www.nngroup.com/articles/ten-usability-heuristics/ (nur in Auszügen gelesen)
- Schweregrad: https://www.nngroup.com/articles/how-to-rate-the-severity-of-usability-problems/
- Aufgaben durchspielen: https://www.nngroup.com/articles/cognitive-walkthroughs/ (nur in Auszügen gelesen)
- Inventar: https://atomicdesign.bradfrost.com/chapter-4/
- Aufnahmekriterien: https://design-system.service.gov.uk/community/contribution-criteria
- Barrierefreiheit: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/ und https://w3.org/TR/wcag-em (nur in Auszügen gelesen)
- Apple: https://developer.apple.com/design/human-interface-guidelines/segmented-controls.md und https://developer.apple.com/design/human-interface-guidelines/pop-up-buttons.md, weitere Seiten pro Komponente
- KI als Prüferin: https://arxiv.org/html/2507.02306v1 und https://arxiv.org/html/2510.17056v1
