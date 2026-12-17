# Cost & Budget ERP Suite Pro — 5 Cost Accounting Modules

🌐 **Language:** **English** | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

**Modular Python desktop ERP suite (`Tkinter + Pillow + Matplotlib + SQLite + OpenPyXL`)** launched from a unified corporate menu (`main.py`) covering **5 end-to-end cost accounting models**: **BOM/Recipe Costing & CVP**, **Departmental Cost Proration**, **Sequential Process Costing**, **Job Orders (`OT`) & Integral Costing**, and **Standard Costing, Variances & Colombian PUC Accounting**.

---

## ERP Suite Modules (`main.py`)

| # | Module | Script | Core Capabilities |
|---|---|---|---|
| 1 | **Standard BOM Costing, CVU & Kardex** | `desktop_app.py` | 5-element recipes (`ING/EMQ/BD/MOD/CIF`), photos & logo, Colombia payroll (`1.4738`), CPP Kardex, CVU, POS & 3 Financial Statements (`8` live languages) |
| 2 | **Departmental Cost Proration** | `modules/app_departamentos.py` | Homogeneous Sections: primary allocation, cascade secondary allocation (`m²`, quality hrs), procurement rates, WIP scenario & functional P&L |
| 3 | **Sequential Process Costing** | `modules/app_procesos.py` | Multi-department equivalent units (`UE`), `CUE`, transferred-in costs under **No Beginning WIP**, **Weighted Average**, and **FIFO (`PEPS`)** |
| 4 | **Job Orders (`OT`) & Integral Costing** | `modules/app_ordenes_integral.py` | Raw-material Kardex (`AVG`/`FIFO` with freight, insurance & discounts), fixed/piecework payroll (`PE 44.58%` / `CO ~46.83%`), shared-cost proration & `OT` CIF rate vs. actual |
| 5 | **Standard Costing, Variances & PUC** | `modules/app_estandar_puc.py` | Standard card (`MPD`, `MOD` with allowance, `TStF + TStV`), **Kardex at Standard vs. Real** PUC entries (`1405/7105/2205`), **7 variances** & root-cause diagnostics |

---

## Architecture

```mermaid
flowchart TB
    L["Unified Suite Launcher<br/>main.py / launch_erp.py"] --> M1["1. BOM Costing, Kardex & CVU<br/>desktop_app.py + engine/*"]
    L --> M2["2. Departmental Proration<br/>modules/app_departamentos.py<br/>engines/departamentos.py"]
    L --> M3["3. Process Costing (AVG / FIFO)<br/>modules/app_procesos.py<br/>engines/procesos.py"]
    L --> M4["4. Job Orders (OT) & Integral<br/>modules/app_ordenes_integral.py<br/>engines/ordenes_integral.py"]
    L --> M5["5. Standard Costs & PUC<br/>modules/app_estandar_puc.py<br/>engines/estandar_puc.py"]
```

---

## Quick Start & Tests

```powershell
git clone https://github.com/solcog9719/Cost-Budget-Calculator-Pro.git
cd Cost-Budget-Calculator-Pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Launch the 5-Module Cost Accounting ERP Suite
.\.venv\Scripts\python.exe main.py

# Or launch Module 1 directly (legacy standalone app)
.\.venv\Scripts\python.exe desktop_app.py

# Run full automated test suite (Module 1 + all 4 new ERP engines)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Repository Structure

```text
├── main.py                              # Unified 5-module Cost ERP Suite Launcher
├── launch_erp.py                        # Windowless ERP Suite launcher
├── ui_theme.py                          # Shared dark corporate UI helpers & styling
├── desktop_app.py                       # Module 1: BOM Costing, Kardex, CVU & 3 Statements (10 tabs)
├── ui_kardex_compras.py                 # Module 1: Purchases book, Weighted Avg Kardex & charts
├── ui_escenarios_cvu.py                 # Module 1: Sensitivity scenarios & CVU break-even UI
├── ui_contable_estados.py               # Module 1: POS accounting, double-entry journal & Statements
├── launch_calculadora.py                # Module 1 direct launcher
├── run_app.bat                          # One-click Windows launcher
├── engines/
│   ├── __init__.py
│   ├── departamentos.py                 # Module 2: Primary/secondary allocation, WIP & functional P&L
│   ├── procesos.py                      # Module 3: Sequential No-II, Weighted Avg & FIFO (PEPS)
│   ├── ordenes_integral.py              # Module 4: OT job sheets, Kardex (flete/seguro/dcto) & payroll PE/CO
│   └── estandar_puc.py                  # Module 5: Standard specs, PUC (1405/7105/2205) & 7 variances
├── modules/
│   ├── app_departamentos.py             # Tkinter + Matplotlib UI for Module 2
│   ├── app_procesos.py                  # Tkinter + Matplotlib UI for Module 3
│   ├── app_ordenes_integral.py          # Tkinter + Matplotlib UI for Module 4
│   └── app_estandar_puc.py              # Tkinter + Matplotlib UI for Module 5
├── engine/                              # Module 1 SQLite, i18n (8 languages), BOM & accounting engines
├── data/
│   └── seed_barrilazo.json              # Module 1 initial dataset
├── docs/                                # Detailed Spanish technical manuals
├── tests/
│   ├── test_costing.py                  # Module 1 tests
│   └── test_engines.py                  # ERP engines (Modules 2–5) exact template tests
├── requirements.txt                     # Pillow, Matplotlib, OpenPyXL, Pandas, Pytest
└── LICENSE                              # MIT License
```

---

## License

Released under the [MIT License](LICENSE).
