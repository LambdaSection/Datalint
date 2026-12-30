# Submission — Berlin Open Data Ideenwettbewerb 2026/27

**E-mail:** opendata@senatskanzlei.berlin.de
**Subject:** `Ideenwettbewerb – DataLint Open Data Audit Berlin — Datenqualität vor der Analyse`
**Deadline:** 2027-01-15 23:59 (e-mail must arrive by then)
**Attachment:** `dashboard.html` (self-contained, ~33 KB) — plus this form as DOCX/PDF.
**Form template:** https://www.berlin.de/moderne-verwaltung/e-government/neu__einreichungsformular_open-data-ideenwettbewerb_berlin_1_.docx (downloaded to cache)

Ready-to-paste answers for the official form fields (all required fields marked * in
the DOCX):

---

## a) Ihr Beitrag

**Titel des Beitrags ***
DataLint Open Data Audit Berlin — Datenqualität vor der Analyse

**Art des Beitrags ***
Dashboard / Datenstory

**Sprache des Beitrags ***
Englisch (mit deutscher Kurzfassung)

**Link zum Beitrag** (optional; attach file as fallback)
https://github.com/LambdaSection/Datalint/tree/main/challenges/berlin-open-data

**Beitrag als Anhang**
`dashboard.html` (self-contained data story / dashboard)

## b) Kurzbeschreibung * (max. 1,500 characters incl. spaces)

Berlin publishes over 2,600 open datasets — but how clean are they before anyone analyses or trains a model on them? This data story applies DataLint, an open-source data-validation tool, to two datasets from daten.berlin.de.

Case 1 — Radzähldaten in Berlin (hourly bike counts, 2012–2025): DataLint flags two stations with >20% missing hours in 2025 (19-TS-MON 25.4%, 04-MI-NO 22.6%), 21 highly correlated station pairs and 7 station columns drifting between 2024 and 2025. The deeper audit finds schema drift across year sheets (26→35 stations, column counts 27–38, header line breaks, trailing empty columns), a duplicated year ("Jahresdatei 2012" contains all of 2013, 8,760 cells identical to "Jahresdatei 2013"), missing markers that switch between empty strings and empty cells, and the value 0 used both for real zero counts and for "no/unplausible data".

Case 2 — Suchbegriffe daten.berlin.de (portal search terms, 2019–2026, 80,931 month–term rows): statistical checks pass, but semantic issues remain: placeholder term "0000000000" (144,614 impressions), 3,722 URL-encoded terms (%20) and 3,600 case/whitespace variant groups.

The self-contained dashboard visualises these findings and gives concrete data-quality feedback to the data providers. Everything is reproducible with the included audit.py.

## c) Verwendete Datensätze

| Nr. | Name des Datensatzes * | Link * |
| ---: | --- | --- |
| 1 | Radzähldaten in Berlin | https://daten.berlin.de/datensaetze/radzahldaten-in-berlin |
| 2 | Suchbegriffe daten.berlin.de | https://daten.berlin.de/datensaetze/suchbegriffe-daten-berlin-de |

**Weitere Datenquellen**
Keine (nur die beiden Datensätze von daten.berlin.de; das Suchbegriffe-JSON wurde
über den auf der Datensatzseite verlinkten öffentlichen Quellcode-Repo
`berlinonline/berlin_dataportal_searchterms` geladen).

## d) Methodik und Werkzeuge *

Reproducible Python pipeline (`audit.py`) using pandas/openpyxl and DataLint 0.3.0 CLI.

1. Download both source files, record URL, license and SHA-256 (`artifacts/sources.json`).
2. Parse all 14 yearly sheets of the Radzähldaten XLSX read-only; normalise station
   headers (commissioning date, line breaks); compute completeness, zero share,
   schema/station churn and check the duplicated 2013 period.
3. Export tidy CSVs for 2024 and 2025 (cached, not redistributed) and run:
   `datalint validate` on 2025; `datalint profile 2024 --learn`;
   `datalint profile 2025 --profile` (drift); plus a direct
   `datalint validate` on the workbook to test Excel support.
4. Flatten the Suchbegriffe JSON to 80,931 rows; run `datalint validate`; audit
   semantic quality (percent-encoding, placeholder terms, case/whitespace variants).
5. Generate `dashboard.html` from the JSON results (inline SVG charts, no external
   assets).

Re-run everything with:
`python challenges/berlin-open-data/audit.py` (~53 s; dependencies: Python 3.14,
pandas, openpyxl, DataLint 0.3.0). Prepared scripts:
https://github.com/LambdaSection/Datalint/tree/main/challenges/berlin-open-data

**Einsatz generativer KI ***
☑ Ja
Werkzeug und Zweck: OpenCode (AI coding agent) für Code-Gerüst, Analyse-Skripte und
Textentwürfe. Alle Zahlen wurden mit `audit.py` reproduziert und gegen die Daten
geprüft.

**Lizenz der Inhalte ***
CC BY 4.0

## e) Quellcode — nur bei Software

**Link zum öffentlichen Quellcode**
https://github.com/LambdaSection/Datalint/tree/main/challenges/berlin-open-data

**Softwarelizenz**
MIT

## f) Feedback zu den verwendeten Datensätzen *

**Qualität der Datensätze ***
- **Radzähldaten in Berlin:** Das Blatt `Jahresdatei 2012` enthält komplett das Jahr
  2013 (8.760 Zellen identisch mit `Jahresdatei 2013`) — Duplikat. Fehlwerte sind je
  nach Jahr unterschiedlich kodiert (leere Zelle vs. leerer String; 2014–2019 `''`,
  2020–2025 `None`, 2019/2025 gemischt). Die Legende definiert 0 als „keine (0) oder
  unplausible Zähldaten“; 0 kommt aber auch als plausibler Nachtwert vor (2019 10,5 %
  aller Zellen, 2025 4,4 %) — echte Nullwerte und Fehlwerte sind nicht unterscheidbar.
  Rekonstruierte Werte sind nur über Excel-Zellfarben markiert (2025 z. B. 3.415
  Zellen in den ersten 2.000 Zeilen) und gehen beim CSV-Export verloren. Spaltenzahl
  und Stationen ändern sich (26→35 Stationen, 27→38→36 Spalten, 2 bzw. 4 leere
  Spalten 2021/2023, Stationscodes mit Einbaudatum und Zeilenumbruch im Header).
  2025 fehlen bei `04-MI-NO` 22,6 % und bei `19-TS-MON` 25,4 % der Stunden; 2019
  fehlt eine Stunde (8.759 statt 8.760).
- **Suchbegriffe daten.berlin.de:** Der Platzhalterbegriff `0000000000` sammelt
  144.614 Impressions in 28 Monaten und wäre naiv der Top-Suchbegriff. 3.722 Begriffe
  sind URL-kodiert (z. B. `gender%20datenreport`), 3.600 Gruppen unterscheiden sich
  nur durch Groß-/Kleinschreibung oder Leerzeichen. Ohne Normalisierung werden
  identische Suchanfragen getrennt gezählt.

**Fehlende Daten**
- Radzähldaten: keine expliziten Qualitätsflag-Spalten (gemessen / rekonstruiert /
  ungültig / keine Daten) im Datenexport; keine Angabe, ob 0 ein Fehlwert ist; 2019
  fehlt eine Stunde; 2025 fehlen bei zwei Stationen >20 % der Stunden.
- Suchbegriffe: keine normalisierten/dekodierten Begriffe, keine Dokumentation zu
  Platzhalter-/Bot-Begriffen oder Mindestmengen, keine Schema-Version und kein
  dokumentierter Monats-Cutoff (letzter Monat 2026-11 bei Snapshot 2026-12-29).

**Wünsche und Anregungen**
- Radzähldaten: abgeleitete Tidy-CSV (ISO-8601-Zeitstempel, Stationscode, Wert,
  Qualitätsflag) mit stabilem, versioniertem Schema; 0 nicht mehr als Fehlwert
  überladen; Rekonstruktionsflags exportieren; Blatt `Jahresdatei 2012` korrigieren;
  Header ohne Einbaudatum/Zeilenumbrüche und ohne leere Spalten; Datenwörterbuch.
- Suchbegriffe: Begriffe URL-dekodieren und normalisieren (Rohwert mitführen),
  Platzhalter/Bots flaggen oder filtern, Cutoff und Aktualisierungsrhythmus
  dokumentieren, Schema-Version einführen, zusätzlich CSV-Langformat/API anbieten.

## g) Kontaktdaten für Rückfragen (nicht öffentlich)

**Einreichung als ***
Einzelperson (oder Team — bitte auswählen)

**Name des Teams, der Gruppe oder Organisation**
[optional]

**Vorname und Nachname ***
[VOLLSTÄNDIGER NAME]

**E-Mail-Adresse ***
[E-MAIL]

---

## Pre-send checklist

- [ ] Fill `[VOLLSTÄNDIGER NAME]`, `[E-MAIL]`, choose Einreichung als
- [ ] Ensure `challenges/berlin-open-data/` (and PR #13) is merged into `main` so the GitHub link works
- [ ] Attach `dashboard.html` (and PDF export if desired) to the e-mail
- [ ] Verify short description is ≤1,500 characters (check script below)
- [ ] Send to opendata@senatskanzlei.berlin.de before **2027-01-15 23:59**
- [ ] Save confirmation e-mail; update `challenges/WATCHLIST.md` + `REPORT.md` status

### Short description character count check

```bash
python - <<'EOF'
from pathlib import Path
text = Path("challenges/berlin-open-data/SUBMISSION.md").read_text(encoding="utf-8")
block = text.split("## b) Kurzbeschreibung * (max. 1,500 characters incl. spaces)")[1].split("## c)")[0].strip()
print(len(block), "characters")
EOF
```
