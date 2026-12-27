# Wortliste BudgetBuddy

Festgelegte Begriffe. Immer genau so verwenden, keine Synonyme. Neue Begriffe erst nach Aarons OK eintragen.
Regeln: siehe Abschnitt «UX-Writing» in `CLAUDE.md`.

## Begriffe
| Begriff | Bedeutung | Nicht verwenden |
|---|---|---|
| Budgetvorlage | Grundplan für jeden neuen Monat | Template, Vorlage-Plan |
| Budgetplan | Ein ganzer Plan, z. B. «Privat» | Haushalt, Budget-Set |
| Monat starten | Ablauf bei Lohneingang: planen, bezahlen, verteilen | Monat eröffnen |
| Monat abschliessen | Ablauf am Monatsende: aufnehmen, was passiert ist | Monatsende-Abgleich |
| Einnahmen · Ausgaben · Sparen | Die drei Gruppen | Kosten, Posten |
| Fix · Rückstellung · Flexibel | Typen von Ausgaben | Fixkosten-Typ, variabel |
| Rückstellungskonto | Konto für alle Rückstellungen | Rückstellungstopf |
| Reservenkonto | Sparkonto, das Überschreitungen auffängt | Reservekonto, Notgroschen |
| Übertrag | Restbeträge, die in den nächsten Monat gehen | Überschuss, Carry-over |
| Restbetrag | Was von einem flexiblen Budget übrig ist | Rest-Saldo |
| entnommen | Geld, das vom Reservenkonto genommen wurde | belastet, Defizit |
| So viel sollte drauf sein | Erwarteter Kontostand | Soll |
| Stand laut E-Banking | Tatsächlicher Kontostand | Ist, Saldo |
| mehr / weniger als erwartet | Abweichung | Differenz |
| Noch zu verteilen · Alles verteilt · Zu viel verteilt | Stand der Planung | Überschuss, Bilanz |
| Bezahlung: Manuell / Automatisch | Wie eine Ausgabe bezahlt wird | Rechnung/Abo, «Ich zahle selbst», belastet |
| Rechnungen bezahlen | Start-Schritt für manuelle Zahlungen | Rechnungen verbuchen |
| Geld überweisen | Start-Schritt 3: holen aufs Lohnkonto, überweisen vom Lohnkonto (ab 24.12.2026, vorher «Geld verteilen») | Geld verteilen, Umbuchen, Transfers |
| Aufs Lohnkonto holen · Vom Lohnkonto überweisen | Abschnitte in «Geld überweisen» | Vom <Konto> holen |
| verteilen | Nur Planung: Noch zu verteilen, Alles verteilt, Neu verteilen | für Überweisungen |
| Funktion | Lohnkonto, Rückstellungskonto oder Reservenkonto, zeigt auf genau ein Konto | Rolle, Typ |
| Lohnkonto | Funktion: Hier geht der Lohn ein, von hier wird verteilt | Hauptkonto (ist nur ein Beispielname) |
| Konto | Frei benanntes Konto oder Unterkonto | Topf, Kasse |
| Zielbetrag · Aktueller Stand | Felder eines Kontos | Sparziel-Saldo, Startsaldo |
| Bezahlen aus | Quelle einer ausserordentlichen Rechnung | Finanzieren über, Belasten |
| Neu einplanen | Rechnung aus dem Lohn bezahlen und beim Planen verteilen | Budgetieren |
| Vom <Konto> holen | Verrechnung ist grösser als die Überweisung | Rückbuchung |
| Rechnungen prüfen | Start-Schritt 2: abhaken, ob eingegangen; Betrag, Ausgleich, Fälligkeit; ausserordentliche Rechnungen (1.4) | Rechnungen erfassen |
| eingegangen | Haken bei einer Rechnung; Zählung «x von n eingegangen» (1.4, 27.12.2026) | geprüft, eingetroffen, angekommen |
| Fälligkeit verschieben | Rechnung nicht eingegangen: neuer Fälligkeitsmonat in der Vorlage (1.4) | Rechnung verschieben, Später |
| Nächster Lohn in x Tagen · morgen · heute | Today: erwarteter Lohneingang, Nebeninfo unter «<Monat> · Läuft» (27.12.2026) | Lohn erwartet am, fällig |
| CHF x überweisen · CHF x holen | «!»: Plan nach dem Überweisen geändert (1.4) | Differenz, nachbuchen |
| Noch überweisen · Noch holen | Summenzeile beim «!», darüber die geänderten Positionen «alt → neu» (27.12.2026) | Differenz |
| Neu geplant · Schon überwiesen | Nur bei alten Haken ohne Positionen | Ist, bereits gebucht |
| Rechnungen bezahlen | Start-Schritt 5: abhaken, vom Konto der Position | Rechnungen verbuchen |
| Budget verteilen | Start-Schritt 3: Plan geht auf (CHF 0.00 zu verteilen); Untertitel «Alles verteilt · CHF x zu verteilen · CHF x zu viel verteilt» (27.12.2026) | Planen, Budget ausgleichen |
| Ausgleichen aus | Quelle, wenn Geld fehlt | Finanzieren, Belasten |
| Überschuss an | Ziel, wenn zu viel da ist | Rückbuchung |
| Neu einplanen · Neu verteilen | Ausgleich über die Planung des Monats | Budgetieren |
| Teilbetrag auf anderem Konto | Teil eines Budgets auf einem zweiten Konto | Split |
| Übertrag <Budget> | Restbetrag, der noch auf dem Konto des Budgets liegt | Carry-over |

## Buttons (Muster)
| Button | Wo |
|---|---|
| Betrag bestätigen / Anderen Betrag eingeben | Lohn, Rückstellungskonto, Reservenkonto |
| Alle als bezahlt markieren | Rechnungen bezahlen |
| Alle als eingegangen markieren | Rechnungen prüfen |
| Alle als überwiesen markieren | Geld überweisen |
| Verschieben | Fälligkeit (Sheet-Kopf) |
| Abschluss starten | Today, jederzeit (1.4) |
| Mit Abweichung fortfahren | Abgleich mit Abweichung |
| Nur im <Monat> ändern / Auch Vorlage ändern | Position im Monat ändern |
| Monat starten / Monat abschliessen | Hub |
| Sichern / Abbrechen / Fertig / Schliessen | Sheet-Kopf (Fertig/Schliessen nur ohne Eingaben) |
