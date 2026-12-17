# Kosten- & Budgetrechner Pro — Buchhaltung, Kardex & CVU

🌐 **Sprache:** [English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | **Deutsch** | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)


> **ERP-Suite-Update:** Dieses Repository enthält jetzt eine **Modulare Kostenrechnungssuite mit 5 Modulen** über `python main.py`: (1) Rezeptur-Kalkulation, Kardex & CVU (`desktop_app.py`), (2) Kostenstellenumlage/Abteilungen (`modules/app_departamentos.py`), (3) Prozesskostenrechnung Ø/FIFO (`modules/app_procesos.py`), (4) Fertigungsaufträge OT & Integralfall (`modules/app_ordenes_integral.py`) und (5) Plankostenrechnung, Abweichungen & PUC (`modules/app_estandar_puc.py`).
**Native Python-Desktop-Anwendung (`Tkinter + Pillow + Matplotlib`)** auf Basis von **SQLite** mit **Live-Umschalter für 8 Sprachen (`engine/i18n.py`)**. Migriert und erweitert Excel-Kalkulationsmodelle (`BARRILAZO.xlsm` / `BARRIL_V2`) in eine vollständige Suite für **Produktkalkulation (mit Fotos & Firmenlogo)**, **Einkaufsbuch & gleitenden Durchschnitt (Kardex CPP)**, **Kosten-/Mengenszenarien**, **Break-Even-Analyse (CVU)**, **POS-Buchhaltung** und **3 Finanzberichte + KPI-Dashboard**.

---

## Hauptfunktionen

- **Firmenbranding & Produktfotos (`desktop_app.py` + Pillow):**
  - Laden Sie ein benutzerdefiniertes **Firmenlogo** in die Kopfzeile und ändern Sie jederzeit den Firmennamen.
  - Laden und verwalten Sie **Produktfotos** für jede Rezeptur (gespeichert in `data/media/`, sichtbar im visuellen Katalog und im Excel-Export).
- **Stückkosten-Engine (`engine/costing.py`):**
  - 5-Elemente-Stückliste (BOM): **Zutaten (`ING`)**, **Verpackung (`EMQ`)**, **Getränke (`BD`)**, **Direkte Arbeit (`MOD`)** inkl. Lohnzusatzfaktor (`1.4738`) und **Gemeinkosten (`CIF`)**.
  - Gebinde-zu-Einheit-Umrechnung inkl. Schwundzuschlag (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Umschaltbare Preisformel: **Handelsspanne auf Verkaufspreis** (`CPT / (1 - m)`) vs. **Aufschlag auf Kosten** (`CPT * (1 + m)`).
  - Fixkostenumlage über 8 Zahlungsrhythmen + Arbeitstagskalender (`corregido`: `243` vs. `exacto_sheets`: `122`).
- **Einkaufsbuch & Kardex CPP (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - Erfassung von Einkäufen inkl. Fracht, Lieferanten, Belegnummer und Zahlungsart (`efectivo`, `banco`, `credito`).
  - Chronologisches **CPP-Bestandsbuch**, automatischer Rezeptabgang bei POS-Verkäufen, Engpasswarnungen, Lieferantenanalyse und Katalogsynchronisierung.
- **Szenarien & Kosten-Volumen-Gewinn (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - Globale und zutatenspezifische Sensitivität für **Preis (%)** und **Rezeptmenge (%)**.
  - **Break-Even-Analyse** (Einprodukt & gewichtetes Mehrproduktportfolio) für `Monatlich`, `14-tägig` und `Wöchentlich` inkl. Sicherheitsmarge, `GAO` und CVU-Kurve.
- **POS-Buchhaltung (`SistemaContableTab` + `engine/accounting.py`):**
  - POS-Verkäufe mit automatischem Kardex-Abgang, Fixkostenzahlungen, Eröffnungssalden und **Journal mit doppelter Buchführung (`Soll == Haben`)**.
- **3 Finanzberichte & KPI-Dashboard (`EstadosFinancierosTab`):**
  - **GuV (Erfolgsrechnung)**, **Kapitalflussrechnung** und automatisch ausgeglichene **Bilanz (`SUMAS IGUALES = $0.00`)** sowie **9-Blatt-Excel-Export (`engine/storage.py`)**.

---

## Architektur

```mermaid
flowchart LR
    SEED["BARRILAZO Echtdaten-Seed<br/>data/seed_barrilazo.json"] --> DB["SQLite + Medienspeicher<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Kalkulations- & Lohn-Engine<br/>engine/costing.py"]
    DB --> KAR["Kardex Gleitender Ø<br/>engine/kardex.py"]
    DB --> SCV["Szenarien & CVP<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Buchhaltung & 3 Abschlüsse<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Tkinter + Matplotlib Desktop-UI<br/>desktop_app.py (10 Tabs)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Die 10 Tabs der Desktop-App

| # | Tab | Inhalt |
|---|---|---|
| 1 | **Dashboard** | KPI-Karten + 4 Matplotlib-Diagramme (Preis vs. CPT, Kostenverteilung, Fixkosten, Stückgewinn) |
| 2 | **Kalkulation (+ Foto)** | Produktfoto-Upload, Rezeptur-Builder (`ING/EMQ/BD/MOD/CIF`), Margen-/Aufschlagkalkulation |
| 3 | **Katalog** | Visuelle Produktkarten-Galerie + monatliches Verkaufsbudget & Break-Even |
| 4 | **Materialien** | CRUD für Zutaten, Verpackung und Getränke mit Schwundmarge |
| 5 | **Arbeit (MOD)** | Lohnzusatzfaktor (`1.4738`), Arbeitstage, Stunden- und Minutensätze |
| 6 | **Fixkosten** | Periodisierte Fixkosten + Kategorieübersicht & editierbare CIF-Sätze |
| 7 | **Einkauf & Kardex** | Einkaufsbuch mit Fracht, Kardex CPP und Lieferantendiagramm |
| 8 | **Szenarien & CVP** | Preis-/Mengensimulator + Ein-/Mehrprodukt-CVP und Break-Even-Kurve |
| 9 | **Buchhaltung (POS)** | POS-Verkäufe, Fixkostenzahlungen, Hauptbuchjournal & Eröffnungssalden |
| 10 | **3 Abschlüsse & KPIs** | GuV, Cashflow, Bilanz, 6 Kennzahlenkarten & 4 Executive-Diagramme |

---

## Schnellstart & Tests

```powershell
git clone <REPOSITORY_URL>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

.\.venv\Scripts\python.exe desktop_app.py
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Dokumentation & Lizenz

- [Architektur, Kalkulation, Arbeit & Fotos (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [Kardex & CVP-Analyse (ES)](docs/KARDEX_Y_CVU.md) · [Buchhaltung & Finanzberichte (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [Benutzerhandbuch (ES)](docs/GUIA_USUARIO.md)
- Veröffentlicht unter der [MIT-Lizenz](LICENSE).
