# BudgetBuddy: Plan Version 1.0

Von Aaron am 04.12.2026 freigegeben.

**Ziel:** PWA für privates Zero-Based-Budgeting mit Rückstellungen. Genutzt auf dem iPad und im Browser auf dem MacBook.
**Umfang 1.0:** alles ausser Statistik und mehreren Budgetplänen. Was drin ist, muss vollständig funktionieren.
**Reihenfolge:** zuerst mindestens eine Frontend-Runde im Test-Artefakt (mit Demo-Datenbank), danach das Backend.
**Native App:** vorerst kein Thema (Aaron, 04.12.2026).

## Pakete

| # | Paket | Inhalt |
|---|---|---|
| 1 | Setup | Repository, Grundgerüst (`index.html`, `sw.js`, Manifest, Icons, `config.js`), `CLAUDE.md`, `docs/STATUS.md`, `tools/build-preview.py`, `tools/preview-mock.js`, Test-Artefakt |
| 2 | Layout | Schwebende Tab-Leiste oben (Today, Abschlüsse, Settings), Seitenleiste umschaltbar, Plan-Wechsler «Privat» |
| 3 | Budgetvorlage | Einnahmen; Ausgaben fix, Rückstellung (÷3/÷6/÷12) und flexibel, jeweils Rechnung oder Abo; Sparkonten mit Reservenkonto. Muss auf CHF 0.00 aufgehen |
| 4 | Monat starten | Lohn bestätigen → Rechnungen → Rückstellungskonto abgleichen → Start nur bei CHF 0.00 → Erfolg |
| 5 | Today | Datum, Countdown bis zum Abschluss, Rechnungen zum Abhaken |
| 6 | Monatsabschluss | Restbeträge erfassen → Reservenkonto abgleichen, Differenz zuordnen → abschliessen; Liste der vergangenen Monate |
| 7 | Frontend-Iteration | Aaron testet und kommentiert im Artefakt, bis das Frontend stimmt |
| 8 | Backend | `supabase-setup.sql` (Tabellen `plans`, `months`, `settings`, RLS), E-Mail-Login, Speichern |
| 9 | Absicherung | Offline-Start und Zwischenspeicher, Export (JSON), `keepalive.yml`, `tools/test_app.py` |
| 10 | Release 1.0 | Nach Aarons Freigabe: Fast-Forward `test` → `main`, Pages prüfen |

## Später (nicht in 1.0)
- Statistik (Trends, Auswertungen Sparkonten und Rückstellungen)
- Mehrere Budgetpläne
- Notizen für künftige Monate (Flow 7)
- Suche
