# Stand

**Jede neue Session liest zuerst diese Datei und macht hier weiter.**

- **Test-Artefakt (immer dasselbe):** https://claude.ai/artifact/NycPc77s6UA2ekCeaBLrH6 (slug `b1f75f68-5376-4098-bc5d-9cb40bb3a881`). Republizieren mit `publish_files` (mode `patch`), `slug` und aktuellem `base_version`.
- **Aktuelle Testversion:** 1.0 Test 3 (06.12.2026), Artefakt-Version `1796597889-3669`
- **Live:** noch nicht (erst nach Paket 10 und Aarons Freigabe)
- **GitHub:** Repository `pkzfjz7mzf-web/budgetbuddy` existiert noch nicht. Aaron legt es später an («zuerst testen»). Bis dahin nur lokal committet. Achtung: Ohne Push geht die Arbeit verloren, wenn die Session endet.

## Pakete
- [x] 1 Setup: Grundgerüst, CLAUDE.md, Build-Skript, Demo-Datenbank, Test-Artefakt
- [x] 2 Layout: Tab-Leiste oben, Seitenleiste, Plan-Wechsler
- [x] 3 Budgetvorlage inkl. Ersteinrichtung
- [x] 4 Monat starten
- [x] 5 Today
- [x] 6 Monatsabschluss
- [ ] 7 Frontend-Iteration mit Aaron ← **hier** (Test 3 publiziert, Test 4 als Nächstes)
- [ ] 8 Backend (Supabase-Schema, Login)
- [ ] 9 Absicherung (Offline, CSV-Export, Keepalive, test_app.py)
- [ ] 10 Release 1.0

## Runde 1 → Test 2 (Aarons Kommentare vom 04./06.12.)
- Plus-Icon bei «verwalten» entfernt, stattdessen Pfeil.
- Beträge pro Monat oder pro Jahr (gekoppelte Felder) bei Einnahmen, Fix, Flexibel, Sparen. Gespeichert wird der zuletzt eingegebene Wert (`yearly` optional, `amount` = Monatsbetrag gerundet).
- Reservenkonto: bleibt im Abschluss (Begründung aus Flows 2.3: Abschluss = aufnehmen; Entnahmen bei überzogenen Flex-Budgets gehören zum alten Monat). Neu: «Betrag bestätigen» als Normalfall, sonst Stand eingeben und Budget per Chip wählen (Aufteilen optional).
- Gleiches Muster für Lohn und Rückstellungskonto. Rechnungen: «Alle als bezahlt markieren».
- Testumgebung: Datum im Test-Band einstellbar («Heute ist …», «Echtes Datum»).
- Ganze App gegen die UX-Regeln geprüft (siehe CLAUDE.md).

## Runde 2 → Test 3 (06.12.)
- Fix: Aufklappen («Wie wird das berechnet?») und Tippen auf Feldbeschriftungen in Sheets funktionierten nicht.
- Konten: Freitext-Liste im Plan (`plan.accounts`, ein Lohnkonto). Ersteinrichtung «Deine Konten», Settings › Konten. Jede Position hat `account`.
- Bezahlung «Manuell / Automatisch» ohne Standardwert (`pay: manual|auto`, alte Werte bill/sub werden beim Laden übersetzt).
- Rechnungen: fällige Rückstellungen plus manuelle Fixkosten jeden Monat; automatische nur als Hinweis.
- Neuer Start-Schritt 3 «Geld verteilen»: Überweisungen vom Lohnkonto pro Zielkonto zusammengezählt, abhakbar, erst bei CHF 0.00 möglich. Rückstellungskonto prüfen ist jetzt Schritt 4 (nach der Überweisung).
- UX-Writing-Regeln in CLAUDE.md, Wortliste docs/WORDING.md.

## Nächstes: Test 4 (mit Aaron vereinbart)
- Ausserordentliche Rechnungen im Schritt «Rechnungen bezahlen»: «+ Rechnung hinzufügen» mit «Bezahlen aus» (Reservenkonto, ein Budget, Neu einplanen). Verrechnung: Überweisung an das Quellkonto wird kleiner; beim Reservenkonto als Entnahme mit Kategorie zählen. Grenzfall: Konto ohne Überweisung → «vom Konto aufs Lohnkonto holen».
- Vor dem Bauen: neue Texte als Tabelle Aaron zeigen (UX-Writing-Regel 7).

## Offene Fragen an Aaron
- Was sollen **+** und **Suche** oben rechts tun? Noch weggelassen.
- Rechnungslogik: Fällige Rechnungen aus Rückstellungen erscheinen in Today und im Start, Abos automatisch erledigt. Passt das?
- Abgeschlossene Monate sind nur lesbar. In der Skizze steht «bearbeiten». Was soll danach noch änderbar sein?

## Notizen
- Prüfung mit Playwright (iPad-Grösse, Chromium): Abschluss Dezember → Start Januar mit beiden Abgleich-Wegen, Vorlage mit Jahresbetrag, Datum simulieren. Keine Fehler.
- Kommentar-Threads im Artefakt sind noch offen (nicht beantwortet/aufgelöst).
