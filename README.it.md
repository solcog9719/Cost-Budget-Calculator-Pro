# Calcolatore Costi e Budget Pro — Contabilità, Kardex & CVU

🌐 **Lingua:** [English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | **Italiano** | [日本語](README.ja.md) | [简体中文](README.zh.md)


> **Aggiornamento Suite ERP:** Questo repository include ora una **Suite Modulare di Contabilità Industriale in 5 moduli** avviabile con `python main.py`: (1) Calcolatore Ricette/BOM & CVU (`desktop_app.py`), (2) Ripartizione per Reparti (`modules/app_departamentos.py`), (3) Costi per Processo Media/FIFO (`modules/app_procesos.py`), (4) Ordini di Produzione OT & Caso Integrale (`modules/app_ordenes_integral.py`) e (5) Costi Standard, Scostamenti & PUC (`modules/app_estandar_puc.py`).
**Applicazione desktop Python nativa (`Tkinter + Pillow + Matplotlib`)** basata su **SQLite** con **selettore live in 8 lingue (`engine/i18n.py`)**, che migra ed espande sistemi di calcolo costi Excel (`BARRILAZO.xlsm` / `BARRIL_V2`) in una suite completa di **Costificazione Prodotti (con Foto & Logo Aziendale)**, **Registro Acquisti & Kardex Media Ponderata (CPP)**, **Scenari Costi/Quantità**, **Punto di Pareggio CVU**, **Contabilità POS** e **3 Bilanci Finanziari + Dashboard KPI**.

---

## Funzionalità Principali

- **Identità Aziendale & Foto Prodotti (`desktop_app.py` + Pillow):**
  - Carica e salva un **Logo Aziendale** personalizzato nell'intestazione e aggiorna il nome commerciale in qualsiasi momento.
  - Carica, visualizza e gestisci **foto per ogni prodotto** (salvate in `data/media/`, mostrate nel catalogo visivo ed esportate in Excel).
- **Motore di Costo Unitario (`engine/costing.py`):**
  - Distinta base a 5 elementi: **Ingredienti (`ING`)**, **Imballaggi (`EMQ`)**, **Bevande (`BD`)**, **Manodopera Diretta (`MOD`)** con fattore contributivo (`1.4738`) e **Costi Indiretti (`CIF`)**.
  - Conversione lotto → unità con margine di scarto (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Modalità di prezzo selezionabile: **Margine sul Prezzo di Vendita** (`CPT / (1 - m)`) o **Ricarico sul Costo** (`CPT * (1 + m)`).
  - Ripartizione costi fissi su 8 frequenze + calendario giorni lavorativi (`corregido`: `243` vs `exacto_sheets`: `122`).
- **Registro Acquisti & Kardex Media Ponderata (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - Registrazione acquisti con spese di trasporto, fornitori, documenti e metodo di pagamento (`efectivo`, `banco`, `credito`).
  - Scheda cronologica **CPP**, scarico automatico dalle vendite POS, avvisi di giacenza insufficiente, grafici per fornitore e sincronizzazione prezzi nel catalogo.
- **Scenari & Analisi Costo–Volume–Utile (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - Simulatore globale o per singolo ingrediente di variazioni di **prezzo (%)** e **quantità ricetta (%)**.
  - **Punto di Pareggio** monoprodotto e multiprodotto ponderato (`Mensile`, `Quindicinale`, `Settimanale`), Margine di Sicurezza, `GAO` e curva CVU.
- **Contabilità POS (`SistemaContableTab` + `engine/accounting.py`):**
  - Vendite POS con scarico automatico Kardex, pagamenti costi fissi, saldi iniziali e **Libro Giornale in Partita Doppia (`Dare == Avere`)**.
- **3 Prospetti Finanziari + Dashboard KPI (`EstadosFinancierosTab`):**
  - **Conto Economico**, **Rendiconto Finanziario** e **Stato Patrimoniale** automaticamente bilanciato (`SUMAS IGUALES = $0.00`), oltre all'**Export Excel a 9 fogli (`engine/storage.py`)**.

---

## Architettura

```mermaid
flowchart LR
    SEED["Dati Iniziali BARRILAZO<br/>data/seed_barrilazo.json"] --> DB["SQLite + Archivio Media<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Motore Costi & Manodopera<br/>engine/costing.py"]
    DB --> KAR["Kardex Media Ponderata<br/>engine/kardex.py"]
    DB --> SCV["Scenari & CVP<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Contabilità & 3 Bilanci<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Interfaccia Desktop Tkinter + Matplotlib<br/>desktop_app.py (10 Schede)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Schede dell'Applicazione (10 Moduli)

| # | Scheda | Dettagli |
|---|---|---|
| 1 | **Dashboard** | KPI direzionali + 4 grafici Matplotlib (Prezzo vs CPT, Composizione, Costi Fissi, Utile Unitario) |
| 2 | **Costi (+ Foto)** | Foto prodotto, composizione ricetta (`ING/EMQ/BD/MOD/CIF`), calcolo prezzo |
| 3 | **Catalogo** | Galleria visiva con miniature + Budget Mensile Vendite e Break-Even |
| 4 | **Materiali** | Gestione Ingredienti, Imballaggi e Bevande con margine di scarto |
| 5 | **Manodopera** | Fattore previdenziale (`1.4738`), giorni lavorativi, tariffa oraria e al minuto |
| 6 | **Costi Fissi** | Costi fissi ripartiti per frequenza + riepilogo categorie e tassi CIF |
| 7 | **Acquisti & Kardex** | Registro acquisti con trasporto, Kardex CMP e analisi fornitori |
| 8 | **Scenari & CVP** | Simulatore prezzi/quantità + CVP monoprodotto/multiprodotto e grafico |
| 9 | **Contabilità (POS)** | Vendite POS, pagamento costi fissi, libro giornale e saldi iniziali |
| 10 | **3 Bilanci & KPI** | Conto Economico, Flusso di Cassa, Stato Patrimoniale, 6 KPI e 4 grafici |

---

## Avvio Rapido e Test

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

## Documentazione e Licenza

- [Architettura, Costi, Manodopera e Foto (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [Kardex & Analisi CVP (ES)](docs/KARDEX_Y_CVU.md) · [Contabilità e Bilanci (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [Guida Utente (ES)](docs/GUIA_USUARIO.md)
- Rilasciato sotto licenza [MIT](LICENSE).
