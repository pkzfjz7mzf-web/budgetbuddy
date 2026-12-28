# Stand

**Jede neue Session liest zuerst diese Datei und macht hier weiter.**

- **Test-Artefakt (immer dasselbe):** https://claude.ai/artifact/NycPc77s6UA2ekCeaBLrH6 (slug `b1f75f68-5376-4098-bc5d-9cb40bb3a881`). Republizieren mit `publish_files` (mode `patch`), `slug` und aktuellem `base_version`.
- **Aktuelle Testversion:** 1.5 Test 2 (28.12.2026), Artefakt-Version `1798446708-9d54`
- **UX-Audit (Artefakt):** https://claude.ai/artifact/LnuroopuUufvwJPFiQ2bhU, slug `a046adf6-c7fb-4838-a1df-aed1f3a394ab`, Version `1798370557-f982`. Bauen: `python3 tools/audit_capture.py <aufnahme>` und `python3 tools/build-audit.py <aufnahme> <ziel>`, dann alle Dateien mit `publish_files` ablegen.
- **Live:** 1.4 (27.12.2026, Commit `2f97060`) unter https://pkzfjz7mzf-web.github.io/budgetbuddy/
- **GitHub:** `pkzfjz7mzf-web/budgetbuddy`, Arbeitsbranch `test`, live aus `main`.

## Pakete
- [x] 1 Setup: Grundgerüst, CLAUDE.md, Build-Skript, Demo-Datenbank, Test-Artefakt
- [x] 2 Layout: Tab-Leiste oben, Seitenleiste, Plan-Wechsler
- [x] 3 Budgetvorlage inkl. Ersteinrichtung
- [x] 4 Monat starten
- [x] 5 Today
- [x] 6 Monatsabschluss
- [ ] 7 Frontend-Iteration mit Aaron ← **hier** (Test 5 publiziert, warte auf Aarons Feedback)
- [ ] 8 Backend (Supabase-Schema, Login)
- [ ] 9 Absicherung (Offline, Export (JSON), Keepalive, test_app.py)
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

## Runde 3 → Test 4 (07.12.)
- Ausserordentliche Rechnungen: «Rechnung hinzufügen» im Schritt Rechnungen und über + oben rechts (aktueller Monat). Feld «Bezahlen aus»: Reservenkonto, flexibles Budget, «Neu einplanen» (nur vor dem Start).
- Daten: Rechnung mit `src:'extra'`, `source` ('reserve' | Item-ID | 'plan'), `netted` (Verrechnung mit Überweisung, nur wenn vor «Geld verteilen» erfasst), bei 'plan' verknüpfte einmalige Position `item`.
- Wirkung: Überweisung ans Quellkonto wird kleiner («200.00 − 50.00 Galaxus»), negativ → «Vom Reservenkonto holen». Reservenkonto-Soll minus Rechnungen aus dem Reservenkonto. Restbeträge: Budget minus Rechnungen aus dem Budget. Offene Rechnungen aus dem Vormonat wirken nicht erneut.
- Bezahlung als iOS-Auswahlliste mit Haken statt Segmented Control (Aarons Kommentar).
- Nicht vorab gezeigte Texte: «Bezahle sie direkt vom Reservenkonto.» (laufender Monat), «Wähle, woraus du bezahlst.»

## Runde 4 → Test 5 (12.12.)
- Konten und Funktionen vereinheitlicht: freie Konten, Funktionen Lohnkonto / Rückstellungskonto / Reservenkonto zeigen auf je ein Konto (`plan.roles`). Settings: Bereiche «Funktionen» und «Konten». Ersteinrichtung mit drei vorbereiteten Konten.
- Rückstellungen ohne Kontoauswahl. Reservenkonto-Schalter an der Sparposition entfällt, Ziel und Stand am Konto. Reservenkonto-Abgleich merkt sich das Konto (`close.reserve.account`), Funktion kann wandern.
- Hinweis beim Start, wenn das Reservenkonto sein Ziel erreicht hat.
- Migration alter Daten (Test 1–4) geprüft: erwarteter Stand des Reservenkontos unverändert.

## Offene Fragen an Aaron
- **Suche** oben rechts: noch offen (+ ist jetzt «Rechnung hinzufügen»).
- Rechnungslogik: Fällige Rechnungen aus Rückstellungen erscheinen in Today und im Start, Abos automatisch erledigt. Passt das?
- Abgeschlossene Monate sind nur lesbar. In der Skizze steht «bearbeiten». Was soll danach noch änderbar sein?

## Notizen
- Prüfung mit Playwright (iPad-Grösse, Chromium): Abschluss Dezember → Start Januar mit beiden Abgleich-Wegen, Vorlage mit Jahresbetrag, Datum simulieren. Keine Fehler.
- Kommentar-Threads im Artefakt sind noch offen (nicht beantwortet/aufgelöst).

## 23.12.2026 – Backend für den Live-Gang (Paket 8/9)
- Supabase im geteilten Projekt mit dem Gym-Logbuch: Tabellen `bb_plans`, `bb_months`, `bb_settings` mit RLS (`supabase-setup.sql`).
- Neun Regeln für geteiltes Projekt und geteilte Adresse umgesetzt und in `CLAUDE.md` festgehalten.
- Offline: Warteschlange und letzter Stand im Gerät, Nachreichen bei Verbindung.
- Settings › Daten: Sicherung als JSON. CSV-Export auf Aarons Entscheid entfernt (JSON ist vollständig).
- «Was ist neu» erscheint einmal pro Gerät, sobald eine Version ein Datum hat.
- `tools/test_app.py`: 23 Prüfungen, alle OK.
- Ohne Vorab-Freigabe entstandene Texte (Aaron prüft): «Daten», «Sicherung exportieren», «Alle Daten als JSON-Datei», «Im Gratis-Tarif macht Supabase keine Backups. Exportiere deshalb regelmässig.», «Ohne Verbindung: letzter gespeicherter Stand».
- Offen für Live: Repository `budgetbuddy` (noch nicht erreichbar), SQL im Supabase ausführen, Aarons Freigabe, GitHub Pages einschalten.

## 23.12.2026 – Release 1.0
- CSV-Export entfernt (Aarons Entscheid), JSON-Sicherung bleibt.
- Branch `test` auf GitHub, SQL im Supabase ausgeführt (3 Tabellen mit RLS, von Aaron bestätigt).
- Aaron hat 1.0 freigegeben. `test` → `main`, GitHub Pages aus `main`/Root.
- GitHub Pages aktiv: «pages build and deployment» auf fd89fe2 erfolgreich (23.12.2026). Live: https://pkzfjz7mzf-web.github.io/budgetbuddy/
- Nächstes: Aaron testet Login und Speichern auf dem Gerät und macht damit seinen Dezember-Abschluss. Offen: Suche, Rechnungslogik bestätigen, Bearbeiten abgeschlossener Monate.

## 24.12.2026 – 1.1 Test 1 (Aarons Rückmeldungen nach dem ersten Abschluss)
1. Fällige Rückstellungen (manuell und automatisch) werden beim Monatsstart mit der Einzahlung aufs Rückstellungskonto verrechnet (`b.netted`, `provisionNets`). Anzeige zuoberst bei «Rechnungen bezahlen».
2. Rechnen im Betragsfeld («500+150»), Taste «+» neben jedem Betragsfeld, Ergebnis darunter, beim Verlassen ersetzt.
3. Sparen kennt Typ Fix und Rückstellung (z. B. 3b). Begriff überall «Sparen».
4. iPhone: Felder untereinander unter 520 px, Raster ohne Überlaufen, kein Auto-Zoom (maximum-scale=1). Ursache bei Aaron nicht sicher reproduziert (WebKit ohne Überlaufen).
5. Hinweis beim Konto je nach Auswahl (Lohnkonto: keine Überweisung, sonst Überweisung auf «Konto»).
6. Teilbetrag auf anderem Konto (`item.split`).
7. Notizen pro Monat (`plan.notes`), unter «Hinweise», abhakbar.
- Bug: «Aktueller Stand» in den Settings gilt als Korrektur, wenn nach dem letzten Abschluss geändert (`balanceAt`). Bestätigte Stände werden in die Settings nachgetragen.
- Rückstellungskonto: Abweichung wird mit dem Reservenkonto ausgeglichen (Aarons Vorgabe 24.12.), fliesst ins erwartete Reservenkonto ein (`provisionFix`).
- Ohne Vorab-Freigabe entstandene Texte: siehe Chat 24.12., Aaron prüft im Test.

## 24.12.2026 – Release 1.1
- Aaron hat 1.1 nach Test 2 freigegeben («ready für den Go Live»). test_app.py 25/25 OK.

## 24.12.2026 – 1.2 Test 1
- Nicht gestartete Monate folgen der Budgetvorlage (`syncDraft` bei jedem `savePlan` und beim Laden). Erhalten: einmalige Ausgaben, `monthOnly`-Beträge («Nur im <Monat> ändern»), bestätigter Lohn, bezahlte Rechnungen, offene aus dem Vormonat, ausserordentliche. Bei Änderung: «Geld verteilen» und «Rückstellungskonto prüfen» neu bestätigen.

## 24.12.2026 – Release 1.2
- Aaron hat 1.2 freigegeben. Dazu: «Was ist neu» nur aktuelle Version, Button «Frühere Versionen anzeigen».

## 24.12.2026 – 1.3: Geldfluss-Modell
- Paket A: `flows(m)` als einzige Quelle (Überweisungen, Verrechnung, Reservenkonto, Budgetrest). Vergleich alt/neu über 7 Szenarien identisch.
- Paket B: 5 Schritte, Rechnungen prüfen (Betrag, Jetzt/Später, Ausgleich), Übertrag verrechnet, holen zuerst, Ausgleich Rückstellungskonto aus Reservenkonto oder Budget.
- `syncDrafts` nur noch bei Änderungen an Positionen der Vorlage (`saveTemplate`), nicht bei jedem `savePlan`.
- Neu: `docs/GELDFLUSS.md`, `tools/test_model.py` (Pflicht-Szenarien).

## 24.12.2026 – 1.3 Test 2: Texte und Schritte
- Regeln für Zeilen und Schritt-Untertitel (CLAUDE.md UX-Writing 8–10). Schritt 3 heisst «Geld überweisen».
- `startState(m)` / `stepSubs(m)`: Status aller Start-Schritte an einer Stelle; leere Schritte erledigt; Schritt 5 gesperrt bis 3; Ausgleichszahlung abhakbar (`start.provision.fixSent`).
- Entfernt: Text unter «Monat starten», Hinweis in «Rechnungen prüfen», «+» oben rechts.
- iPhone: Untertitel in Zeilen mit Betrag über die ganze Breite (CSS :has).
- test_model.py: 19 Prüfungen.

## 24.12.2026 – Release 1.3
- Aaron hat 1.3 nach Test 2 freigegeben. test_app 26/26, test_model 19/19.

## 24.12.2026 – Sammlung nach dem Januar-Start (Lösungsfindung läuft, nichts gebaut)
Aarons Punkte nach dem echten Start Januar 2027:
1. «Geld überweisen» falsch? Nein, Rechnung stimmt. Erledigt.
2. Zeilen aufklappbar statt Untertitel: Kreis hakt ab, Rest klappt auf, Chevron im Kreis rechts, Unterzeilen mit Zusammensetzung (nicht antippbar). «Wie wird das berechnet?» entfällt. Auch bei Rückstellungs-/Reservenkonto und Summen.
3. Haken in «Geld überweisen» weg. Ursache bestätigt (Testdaten): jede Vorlagenänderung setzt in `syncDraft` `sent`, `transfers`, `provision` zurück; Neu laden allein nicht.
4. «Rechnungen bezahlen» mit Haken bei 6 von 9: `start.pay` ist ein einmal gesetztes Flag.
5. Today nach dem Start: Abschlussdatum ab heute statt ab Monat (`nextPayday`); zeigt bezahlte Rechnungen statt der Rechnungen des nächsten Starts; «bezahlt» in Today falsch; Zeilen uneinheitlich (ausserordentliche mit Pfeil); «Manuell» ohne Information; automatische fehlen.
6. Ferien als fixe manuelle Ausgabe auf Konto Ferien = Überweisung und Rechnung zugleich. Bei Aaron Altlast (stellt auf Sparen um). Lücke in der App bleibt.

Vorgeschlagenes Modell (wartet auf Aarons OK): gespeichert wird das Getane (überwiesener Betrag pro Konto, geprüfter Stand, eingetroffen/bezahlt pro Rechnung), Zustand immer daraus berechnet (! › ✓ › ◐ › ○ › gesperrt), «Später» entfällt, nächster Monat wird beim Start angelegt (für Today). Pakete: 1 Fehler/Zustände, 2 Rechnungen eingetroffen, 3 Today, 4 Aufklappen, 5 Regel Punkt 6.

Entscheide:
- «Später» und das Feld «Wann bezahlst du?» fallen weg.
- Monatliche Fixrechnung beim Start noch nicht eingetroffen: nichts bauen. Schritt 4 bleibt ◐, bis bezahlt. Erst lösen, wenn der Fall eintritt (Aaron 24.12.).

Weitere Entscheide (Aaron 24.12.): Monat = Lohnmonat (Start bis Abschluss, Lohntag nur Erwartung); nächster Monat beim Start als Entwurf. Punkt 6: keine Regel, Rechnungen dürfen von jedem Konto bezahlt werden (Sky über Revolut); Konto in der Zeile. Alle Pakete auf einmal, Test am Schluss.

## 24.12.2026 – 1.4 Test 1 (alle Pakete umgesetzt)
- Zustände aus Daten: `start.sent` = Betrag pro Konto, `transferRows()` mit `diff`, `startState()` liefert done/part/open/warn, Sperren. `syncDraft` setzt nichts mehr zurück. `normalize()` übersetzt alte Haken (true → Betrag), entfernt «Später», `review` → `arrived`.
- Rechnungen: `arrived` pro Rechnung, «Alle als geprüft markieren», `dueSheet` (Fälligkeit verschieben, ändert die Vorlage). «Später» und «Mit n offenen fortfahren» entfernt.
- Lohnmonat: `expectedPayday(key)`, Today «Lohn um den … erwartet», «Abschluss starten» immer; `ensureNextDraft()` beim Start und beim Laden; `closeMonth` ergänzt den Entwurf um Übertrag; Start wartet auf Abschluss des Vormonats (`waitPrev`).
- Today zeigt die Rechnungen des nächsten Starts (gleiche Zeilen wie Schritt 2).
- Aufklappen: `xRow()`, `XOPEN`, `expectBlock(..., parts)`; Geld überweisen, Rückstellungskonto, Reservenkonto, «Erwartete Kontostände». «Wie wird das berechnet?» entfernt.
- `billAccount()`: Konto in Rechnungszeilen.
- Nicht umgesetzt (bewusst): Hinweis im laufenden Monat bei Positionsänderung – Positionen eines laufenden Monats sind nicht änderbar, Vorlagenänderungen gehen in den Entwurf. Automatische monatliche Fixkosten (Miete) sind keine Rechnungen (keine Fälligkeit).
- test_app 26/26, test_model 38/38 (neue Szenarien für Punkte 3, 4, Fälligkeit, Lohnmonat, alte Daten).

## 27.12.2026 – 1.4 Test 2 (Aarons Feedback zu Test 1)
- Abschluss-Schritte zeigten keinen Zustand (Fehler aus Test 1: alte ja/nein-Werte an `stepRow`). Behoben, Schritt 2 erst nach Schritt 1.
- Reihenfolge verbindlich (`startState().open`): offen, wenn alle vorherigen erledigt («!» zählt) oder selbst erledigt und Lohn bestätigt. Gesperrt ohne «Zuerst …» (Aarons Vorgabe).
- «geprüft» → «eingegangen» (Rechnungen), «Nicht eingetroffen» → «Nicht eingegangen».
- «!» in Geld überweisen: Zeile zeigt Betrag der Differenz; aufgeklappt geänderte Positionen (alt → neu) + «Noch überweisen». `start.sent[acc]` = `{amount, lines}`, alte Zahlen bleiben gültig (Rückfall: Neu geplant / Schon überwiesen).
- Today (Sprachchat 24.12.): gross «<Monat> · Läuft» (Chip), klein «Nächster Lohn in x Tagen». Frage «Ist der Lohn schon da?»: in Test 3 umgesetzt.
- Tests: `test_model.py` datumsunabhängig gemacht (Demo richtet sich nach heute). test_app 26/26, test_model 41/41.

## 27.12.2026 – 1.4 Test 3
- Gesperrte Schritte zeigen immer die Nummer (Aarons Vorgabe), auch mit Fortschritt.
- Abschluss-Dialog vor dem erwarteten Lohntag: «Lohn um den TT.MM.JJJJ erwartet. Ist er schon eingegangen?» (Aaron einverstanden).
- «Noch zu verteilen»: Hinweis bei «Geld überweisen», kein eigener Schritt, Karte bleibt.

## 27.12.2026 – 1.4 Test 4 (verworfen) und Test 5
- Test 4 hatte einen Schritt «Budget verteilen» mit eigenem Sheet. Aaron: Sheet doppelt die Positionen, sinnlos. Zurückgenommen (Revert).
- Test 5: 5 Schritte wie vorher. Ist noch etwas zu verteilen, zeigt «Geld überweisen» orange «Noch CHF x zu verteilen» / «CHF x zu viel verteilt» (Aarons Vorschlag).

## 27.12.2026 – 1.4 Test 6
- Oranger Hinweis «Noch CHF x zu verteilen» bei Geld überweisen zurückgenommen (Aaron: inkonsistent, neue Untertitel-Art, nicht ausgegraut). Gesperrt sieht wieder überall gleich aus.
- Offen: Wie versteht man, dass «Noch zu verteilen» Schritt 3 sperrt? Varianten A–C (am Ursprung entscheiden, in Geld überweisen entscheiden, Übertrag automatisch) von Aaron verworfen. Nur mit bestehenden Mustern lösen.

## 27.12.2026 – 1.5 Test 1
- Antippen eines gesperrten Schritts/Buttons hebt den Grund hervor (`showBlocker`, `data-blocked`, `aria-disabled`), folgt Ketten bis zum eigentlichen Grund; Vormonat offen → Toast. Recherche: NN/g (Nielsen, inaktive Controls), WCAG 3 Entwurf «Disabled controls explained».
- Nächstes Vorhaben (Aaron): Designsystem aufsetzen – Komponenten-Inventar auf eigener Doku-Seite (Zustände, Einsatzregeln), danach UX-Audit mit Best Practice. Vorgehen wird Aaron vorgeschlagen.
- test_app 26/26, test_model 46/46.

## 27.12.2026 – 1.4 von Aaron getestet, Designsystem Etappe 1 (Audit)
- Aaron: 1.5 Test 1 getestet, «das ist gut». **1.4 am 27.12.2026 mit Aarons Freigabe live geschaltet** (test_app 26/26, test_model 46/46, Pages erfolgreich). Umstellung von 1.3-Daten simuliert: Vorlage, laufender Monat und Abschlüsse unverändert, nur der nächste Monat kommt als Entwurf dazu. Mit Aarons echten Daten nicht geprüft.
- Vorgehen Designsystem in `CLAUDE.md`. App-Umbau ist die letzte Etappe.
- Variante A (Artefakt-Typ «Design System») verworfen, weil sie eigene Kopien von Tokens und Komponenten braucht. Ziel: App und Doku-Seite laden später dieselben Dateien.
- Audit erstellt: 19 Zeilenarten, 4 Auswahlmuster, Status, Buttons, Farben, Kontrast, Schrift, Bedienung, sechs Fragen an Aaron. Wartet auf Kommentare.
- Nicht geprüft: VoiceOver und echte iPhone-/iPad-Darstellung (Messung in WebKit unter Linux; System-Auswahlen sehen auf iOS anders aus).

## 27.12.2026 – Audit neu aufsetzen
- Aaron: Audit zu radikal und ohne Methode. Recherchieren, wie man es professionell macht, Vorgehen vorschlagen, besprechen, dann durchführen.
- Empfehlungen und sechs Fragen des ersten Audits zurückgezogen (inkl. «Chips fallen weg», «eine Zeile für alles»).
- Vorgehen in sechs Schritten von Aaron grundsätzlich bestätigt. Aaron prüft nicht selbst mit, das fachliche Prüfen liegt bei Claude.
- Rahmen als Entwurf in `docs/designsystem/methode.md`. **Wartet auf Aarons OK**, danach Probelauf nur mit «Monat starten».

## 27.12.2026 – Audit: Probelauf «Monat starten»
- Rahmen von Aaron bestätigt, auch die vier getrennten Prüfer (Agenten).
- Aufnahme: `python3 tools/audit_capture.py <zielordner>` (45 Zustände × iPhone, iPad, MacBook, Bild und Messwerte). Auch als Modul zum Nachstellen.
- Danach: Befunde gegenprüfen (methode.md Abschnitt 7), Inventar mit Urteilen, Aaron zum Kommentieren geben. In der App wird bis zum Umbau nichts geändert ausser Fehlern, und auch die erst nach Aarons OK.
- **Ergebnis:** 64 Einzelbefunde der vier Prüfer, zusammengefasst zu 44 (`docs/designsystem/befunde-start.json`, einzige Quelle; ids F/V/G/Z nie neu vergeben). Situationen in `docs/designsystem/inventar-start.json`. Fehler F1–F11 alle selbst nachgestellt (F8 auf echtem iPhone offen).
- Schwer: F1 zweites Gerät mit altem Stand überschreibt den Monat; F2 Budget im Minus macht den Abschluss unmöglich. Beide in 1.4 live.
- **Wartet auf Aaron:** Entscheide E1–E5 im Artefakt (Fehler als 1.5 beheben? Budget reicht nicht? monatliche Rechnung fehlt? nach dem Start nachsehen? welches Gerät?). An der App ist nichts geändert.
- Danach: übrige Aufgaben gleich prüfen (Today, Position ändern, Abschluss, Einrichtung).

## 28.12.2026 – Version 1.5: Fehler F1–F11
- Aaron: eins nach dem anderen, zuerst die 11 Fehler. Die übrigen Entscheide (E2–E5) kommen danach.
- Alle 11 behoben auf `test`, keine Datenbankänderung nötig (F1 nutzt die vorhandene Spalte `updated_at`).
- F2: Nur der Abschluss ist korrigiert, mehr braucht es nicht: Eine Überschreitung zeigt sich beim Reservenkonto (Hauptablauf in CLAUDE.md). Vorschlag «Rest bezahlen aus» zurückgezogen, Schwere 4 war zu hoch (nur beim Start erreichbar). Meine Testanleitung dazu war im laufenden Monat gar nicht durchführbar.
- **Behoben in Test 2 (in 1.4 live noch drin):** Nach dem Prüfen des Reservenkontos beim Abschluss zählt «Erwartete Kontostände» und ein erneutes Öffnen des Schritts das Sparen des Monats doppelt (CHF 200 zu viel), bis der Monat abgeschlossen ist. Ursache: `lastReserveIst` nimmt den eben bestätigten Stand als Ausgangspunkt. Neu: `reserveStart(m)`.
- F11: Seitenleiste auf dem iPhone liegt über dem Inhalt (nicht entfernt, weil der Entwurf des nächsten Monats sonst nirgends erreichbar wäre).
- Neue Tests: `tools/test_sync.py` (mehrere Geräte, echte Supabase-Bibliothek gegen nachgebildeten Server), `tools/test_befunde.py` (F2–F11, echte Tipps). Gegenprobe: 1.4 fällt durch.
- Nicht prüfbar hier: echtes Supabase, iPhone-Tastatur (F8).
- **Wartet auf Aaron:** Test der Testversion, dann Freigabe für live.

