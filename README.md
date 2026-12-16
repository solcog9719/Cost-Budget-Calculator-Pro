# Cost & Budget Calculator Pro — Accounting, Kardex & CVU Suite

🌐 **Language:** **English** | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

**Native Python desktop application (`Tkinter + Pillow + Matplotlib`)** backed by **SQLite**, with a **live 8-language switcher (`engine/i18n.py`)**, migrating and expanding Excel-based restaurant & production costing systems (`BARRILAZO.xlsm` / `BARRIL_V2`) into a full **Product Costing (with Photos & Business Logo)**, **Weighted Average Kardex**, **Cost/Quantity Scenarios**, **CVU Break-Even**, **POS Accounting**, and **3 Financial Statements + KPI Dashboard** suite.

---

## Key Features

- **Business Branding & Product Photography (`desktop_app.py` + Pillow):**
  - Upload and persist a custom **Business Logo** in the top corporate header and update the business name anytime.
  - Upload, preview, and manage **Photos for Every Costed Product** (stored safely under `data/media/` and embedded into visual catalog cards and Excel exports).
- **Unit Costing Engine (`engine/costing.py`):**
  - 5-element BOM/recipe breakdown: **Ingredients (`ING`)**, **Packaging (`EMQ`)**, **Beverages (`BD`)**, **Direct Labor (`MOD`)** by minute/hour with Colombia benefits factor (`1.4738`), and **Overhead (`CIF`)** allocation rates.
  - Lot-to-unit conversion with spoilage/error margin (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Switchable pricing formula: **Real Gross Margin on Selling Price** (`CPT / (1 - m)`) vs **Cost Markup** (`CPT * (1 + m)`).
  - Fixed-cost proration across 8 frequencies (`semanal`, `quincenal`, `mensual`, `bimestral`, `trimestral`, `cuatrimestral`, `semestral`, `anual`) + switchable working-days calendar (`corregido`: `243` business days/yr vs `exacto_sheets`: `122`).
- **Purchases Book & Weighted Average Kardex (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - Records purchases with freight (`compras + fletes`), suppliers, documents, and payment method (`efectivo`, `banco`, `credito`).
  - Chronological **Promedio Ponderado (CPP)** ledger per supply, automatic stock deduction from POS sales recipes, shortage alerts, supplier share charts, and one-click catalog cost sync from live CPP.
- **Cost & Quantity Scenarios + CVU Break-Even (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - Global and per-ingredient price (`%`) and recipe quantity (`%`) sensitivity simulator showing `CPT` delta, new margin at current prices, and suggested target price.
  - Full **Cost–Volume–Profit (CVU)** engine: Uniproduct & Weighted Multiproduct Break-Even (`Mensual`, `Quincenal`, `Semanal`), accounting proof (`Profit = $0`), Safety Margin, Operating Leverage (`GAO`), Target Profit solver, and classic CVU break-even curve.
- **POS Accounting Ledger (`SistemaContableTab` + `engine/accounting.py`):**
  - POS sales registry (`efectivo`, `nequi`, `transferencia`, `tarjeta`, `credito`) with automatic BOM Kardex consumption.
  - Fixed-cost & payroll payments (`Pagado` / `Por Pagar`) + configurable opening balances and automated **Double-Entry Journal (`Debe == Haber`)**.
- **3 Financial Statements & Executive KPI Dashboard (`EstadosFinancierosTab`):**
  - **Income Statement (P&L):** Gross Sales → Net Sales → Kardex COGS → Gross Profit → Fixed Costs → EBITDA → Depreciation → EBIT → Taxes → Net Income.
  - **Cash Flow Statement:** Opening Cash (`Cash + Bank`) → Inflows → Outflows → Net Cash Flow → Closing Cash/Digital balances.
  - **Balance Sheet:** Auto-verified `SUMAS IGUALES = $0.00` integrating Cash, Kardex CPP Inventory, AR, Net PPE, AP, Taxes Payable, Debt, Initial Capital, and Net Income.
  - **9-Sheet Excel Export (`engine/storage.py`):** Exports `RESUMEN_PRODUCTOS` (with embedded logo & product thumbnails), `RECETAS_BOM`, `INSUMOS`, `MANO_DE_OBRA`, `COSTOS_FIJOS`, `LIBRO_COMPRAS`, `KARDEX_RESUMEN`, `VENTAS_POS`, and `ESTADOS_FINANCIEROS`.

---

## Architecture

```mermaid
flowchart LR
    SEED["BARRILAZO Real Data Seed<br/>data/seed_barrilazo.json"] --> DB["SQLite + Media Store<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Costing & Labor Engine<br/>engine/costing.py"]
    DB --> KAR["Weighted Avg Kardex<br/>engine/kardex.py"]
    DB --> SCV["Scenarios & CVU<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Accounting & 3 Statements<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Tkinter + Matplotlib Desktop UI<br/>desktop_app.py (10 Tabs)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Desktop Tabs (10 Modules)

| # | Tab | Highlights |
|---|---|---|
| 1 | **Dashboard** | KPI cards + 4 Matplotlib charts (Price vs CPT, Cost Breakdown, Fixed Costs, Unit Profit & Margin) |
| 2 | **Costing (+ Photo)** | Product photo uploader, recipe builder (`ING/EMQ/BD/MOD/CIF`), Margin vs Markup pricing |
| 3 | **Catalog** | Visual product card gallery with thumbnails + Monthly Sales Budget & Break-Even simulator |
| 4 | **Supplies** | CRUD for Ingredients, Packaging, and Beverages with spoilage margin |
| 5 | **Labor (MOD)** | Payroll surcharge factor (`1.4738`), workdays calendar, hourly & per-minute rates |
| 6 | **Fixed Costs** | Frequency-prorated fixed costs + category breakdown + editable CIF rates |
| 7 | **Purchases & Kardex** | Purchase book (with freight), Weighted Average Kardex ledger, supplier analytics |
| 8 | **Scenarios & CVP** | Ingredient cost/qty simulator + Uniproduct/Multiproduct CVP & break-even chart |
| 9 | **Accounting (POS)** | POS sales (auto-Kardex deduction), fixed-cost payments, double-entry journal & opening balances |
| 10 | **3 Fin. Statements & KPIs** | Income Statement, Cash Flow, balanced Balance Sheet (`$0.00`), KPI cards & 4 executive charts |

---

## Quick Start & Tests

```powershell
git clone <REPOSITORY_URL>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Launch Desktop App
.\.venv\Scripts\python.exe desktop_app.py
# Or silent Windows launch
.\.venv\Scripts\pythonw.exe desktop_app.py
# Or double-click run_app.bat

# Run automated test suite
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Repository Structure

```text
├── desktop_app.py                       # Main Tkinter app (10 tabs, business logo, dark theme)
├── ui_kardex_compras.py                 # Purchases book, Weighted Avg Kardex & supplier charts
├── ui_escenarios_cvu.py                 # Price/Qty sensitivity scenarios & CVU break-even UI
├── ui_contable_estados.py               # POS accounting, double-entry journal & 3 Financial Statements
├── launch_calculadora.py                # Menu Maestro Pro launcher
├── run_app.bat                          # One-click Windows launcher (pythonw)
├── requirements.txt                     # Python dependencies (Pillow, Matplotlib, OpenPyXL, Pandas, Pytest)
├── README.md                            # English repository documentation
├── README.es.md                         # Spanish repository documentation
├── README.pt.md                         # Portuguese repository documentation
├── README.fr.md                         # French repository documentation
├── README.de.md                         # German repository documentation
├── README.it.md                         # Italian repository documentation
├── README.ja.md                         # Japanese repository documentation
├── README.zh.md                         # Simplified Chinese repository documentation
├── LICENSE                              # MIT License
├── .gitignore                           # Excludes .venv, SQLite runtime DB, uploaded media & .xlsm/.xlsx
├── data/
│   └── seed_barrilazo.json              # Initial operational dataset (14 products, 24 supplies, 78 purchases, 102 sales)
├── engine/
│   ├── __init__.py
│   ├── i18n.py                          # Live 8-language dictionary & persisted UI language preference
│   ├── costing.py                       # BOM costing, MOD factor, workdays & fixed-cost proration
│   ├── kardex.py                        # Weighted Average (CPP) Kardex & supplier summaries
│   ├── scenarios_cvu.py                 # Ingredient sensitivity & CVU modeling
│   ├── accounting.py                    # Double-entry accounting & 3 Financial Statements
│   └── storage.py                       # SQLite repository, media storage & 9-sheet Excel export
├── docs/
│   ├── ARQUITECTURA_COSTEO_Y_BARRIL.md  # Costing formulas, BOM, MOD factor & BARRILAZO migration
│   ├── KARDEX_Y_CVU.md                  # Weighted Avg Kardex math, Scenarios & CVU break-even model
│   ├── CONTABILIDAD_Y_ESTADOS.md        # Accounting identities, journal & 3 Financial Statements
│   └── GUIA_USUARIO.md                  # Step-by-step user manual
└── tests/
    └── test_costing.py                  # Automated unit & integration tests (8 passing cases)
```

---

## Technical Reference (Spanish Docs)

- [Architecture, Costing, Direct Labor & Photos (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md)
- [Weighted Average Kardex, Scenarios & CVU/CVP (ES)](docs/KARDEX_Y_CVU.md)
- [Accounting & 3 Financial Statements (ES)](docs/CONTABILIDAD_Y_ESTADOS.md)
- [User Operations Guide (ES)](docs/GUIA_USUARIO.md)

---

## License

Released under the [MIT License](LICENSE).
