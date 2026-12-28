# Geldfluss-Modell

Mit Aaron festgelegt am 24.12.2026. Gilt für alles, was Geld zwischen Konten betrifft.
Code: `flows(m)` in `index.html`. Szenario-Test: `python3 tools/test_model.py`.

## Grundsatz
Ein Monat ist eine Liste von Geldflüssen `{from, to, amount, kind, label, ref, budget}`.
`ext` steht für «ausserhalb» (Arbeitgeber, Rechnungssteller). Überweisungen, Verrechnungen,
erwartete Kontostände und Budgetreste werden **nur** aus dieser Liste berechnet. Neue Fälle kommen als
neue Flussart dazu, nicht als Sonderfall in einer Anzeige.

## Flussarten
| kind | Von → Nach | Wann |
|---|---|---|
| income | ext → Konto der Einnahme | Lohn (nicht bei «Minderbetrag … neu verteilen») |
| budget | Lohnkonto → Konto der Position | Budgets und Sparen; Teilbetrag auf sein eigenes Konto |
| provision | Lohnkonto → Rückstellungskonto | Monatsanteil jeder Rückstellung (Ausgaben und Sparen) |
| provisionBill | Rückstellungskonto → Lohnkonto | fällige Rückstellung «Jetzt», geplanter Betrag |
| extra | Quelle → Lohnkonto | ausserordentliche Rechnung, verrechnet (vor dem Verteilen erfasst) |
| extraDirect | Quelle → ext | ausserordentliche Rechnung, direkt von der Quelle bezahlt |
| carry | Konto des Budgets → Lohnkonto | Übertrag: Restbetrag liegt noch dort (`m.carryNet`) |
| billFix | Quelle → Lohnkonto / Lohnkonto → Reservenkonto | Rechnung anders als geplant, Ausgleich aus Reservenkonto oder Budget bzw. Überschuss ans Reservenkonto |
| provisionFix | Reservenkonto/Budgetkonto ↔ Rückstellungskonto | Abweichung beim Rückstellungskonto (nach dem Verteilen). Mehrere möglich: Abgehakte Ausgleiche früherer Prüfungen bleiben (`provision.settled`), dazu der aktuelle |

«Neu einplanen» und «Neu verteilen» bei einer Rechnungsabweichung laufen über eine einmalige Position
im Monat (`adj` = Rechnungs-ID): Mehrbetrag als Ausgabe auf dem Lohnkonto, Minderbetrag als Einnahme ohne Fluss.

Flüsse mit gleichem Von- und Nach-Konto ergeben keine Überweisung. Sie bleiben nur in der Liste,
wenn sie ein Budget belasten (`budget`), damit der Budgetrest stimmt.

## Abgeleitete Grössen
- **Überweisungen** (`transfersOf`): pro Konto gegenüber dem Lohnkonto verrechnet, nur Flussarten des Monatsstarts.
  «Holen» (negativ) zuerst, dann «Überweisen».
- **Lohnkonto nach dem Bezahlen** (`salaryAfter`): muss ≥ 0 sein. Im Normalfall genau 0, weil die Vorlage aufgeht.
- **Reservenkonto, sollte drauf sein**: letzter bekannter Stand + alle Flüsse des Monats ins und aus dem Reservenkonto.
- **Rückstellungskonto, sollte drauf sein**: theoretisch, Σ Monatsanteil × Monate seit Fälligkeit + offene Rechnungen aus alten Datenständen (Aarons Vorgabe). Zusammensetzung: `provisionParts()`.
- **Budgetrest** (`flexLeft`): Budget minus alle Flüsse, die dieses Budget belasten.

## Monatsstart: 5 Schritte
1. **Lohn bestätigen**
2. **Rechnungen prüfen**: abhaken, ob eingegangen (Today macht das schon im Vormonat). Betrag korrigieren (Abweichung → «Ausgleichen aus» Reservenkonto · Budget · Neu einplanen
   bzw. «Überschuss an» Reservenkonto · Neu verteilen), Fälligkeit verschieben, ausserordentliche Rechnungen erfassen.
3. **Geld überweisen**: erst wenn 1–2 erledigt und CHF 0.00 zu verteilen ist (ist schon Geld überwiesen, bleibt der Schritt offen). Abschnitte «Aufs Lohnkonto holen», dann «Vom Lohnkonto überweisen». Gespeichert wird der Betrag pro Konto.
4. **Rechnungen bezahlen**: alle manuellen Rechnungen abhaken, jeweils vom Konto der Position.
5. **Rückstellungskonto prüfen**: erst nach Schritt 3. Die Ausgleichszahlung wird abgehakt, erst dann ist der Schritt erledigt. Abweichung → «Ausgleichen aus» Reservenkonto · Budget
   bzw. «Überschuss an» Reservenkonto, als zusätzliche Überweisung.

## Annahmen und bekannte Grenzen
- Rechnungen werden vom Lohnkonto bezahlt.
- «Sollte drauf sein» beim Rückstellungskonto setzt eine vollständige Ansparung seit der letzten Fälligkeit voraus.
  Eine neue Rückstellung mitten im Jahr zeigt beim ersten Prüfen eine Abweichung.
- Ein falscher Monatsanteil in der Vorlage fällt erst auf, wenn die Rechnung kommt oder die Vorlage korrigiert wird.
- «Später» gibt es ab 1.4 nicht mehr. Nicht eingegangen = Fälligkeit verschieben (Vorlage). Verschiebt man im Fälligkeitsmonat, ist auf dem Rückstellungskonto ein Monatsanteil mehr als erwartet (der Rhythmus beginnt einen Monat später); Schritt 5 zeigt das als Abweichung.
- Ab 1.4 bleibt alles änderbar. Was schon überwiesen ist, steht pro Konto in `start.sent` (Betrag). `transferRows()` vergleicht mit dem Plan; die Differenz (`diff`) ist zu überweisen (> 0) oder zu holen (< 0).
- Rechnungen sind keine Flüsse. Bezahlt wird vom Konto der Position (`billAccount()`); das Geld dafür kam mit der Überweisung dorthin.

## Pflicht-Szenarien (tools/test_model.py)
Normaler Monat · Übertrag · Teilbetrag · Steuern CHF 10'000 bei CHF 5'800 Lohn · Rechnung höher (Reservenkonto,
Neu einplanen) · Rechnung tiefer (Neu verteilen) · ausserordentliche Rechnung aus Budget · Fälligkeit verschoben · Vorlage nach dem Überweisen geändert («!») ·
Rückstellungskonto zu wenig (Reservenkonto, Budget) · zu viel · Schritt 3 gesperrt bis 1–2 erledigt.
