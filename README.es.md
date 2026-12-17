# Suite ERP de Costos y Presupuestos Pro — 5 Módulos de Contabilidad de Costos

🌐 **Idioma:** [English](README.md) | **Español** | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

**Suite modular de escritorio en Python (`Tkinter + Pillow + Matplotlib + SQLite + OpenPyXL`)** unificada en un launcher ejecutivo (`main.py`) que integra **5 modelos completos de contabilidad y gestión de costos**: **Costeo Estándar/Recetas & CVU**, **Prorrateo por Departamentos**, **Costeo por Procesos**, **Órdenes de Producción (`OT`) & Caso Integral**, y **Costos Estándar, Variaciones y Contabilización PUC**.

---

## Módulos de la Suite ERP (`main.py`)

| # | Módulo | Script | Capacidades principales |
|---|---|---|---|
| 1 | **Calculadora Estándar, CVU y Kardex** | `desktop_app.py` | Recetas de 5 elementos (`ING/EMQ/BD/MOD/CIF`), fotos y logo, prestaciones Colombia (`1.4738`), Kardex CPP, CVU, POS y 3 Estados Financieros (`8` idiomas en vivo) |
| 2 | **Prorrateo por Departamentos** | `modules/app_departamentos.py` | Secciones homogéneas: reparto primario, subreparto en cascada (`m²`, horas de calidad), aprovisionamiento, supuesto WIP y PyG funcional (*Caso Bicicletas*) |
| 3 | **Costeo por Procesos** | `modules/app_procesos.py` | Flujo físico secuencial multidepartamento con `UE`, `CUE` y arrastre del depto anterior bajo **Sin II**, **Promedio Ponderado** y **PEPS (`FIFO`)** |
| 4 | **Órdenes de Producción (`OT`) & Integral** | `modules/app_ordenes_integral.py` | Kardex MPD (`Promedio`/`PEPS` con flete, seguro y descuento), planilla fija/destajo (`Perú 44.58%` / `Colombia ~46.83%`), prorrateo Planta/Adm/Vtas y hojas `OT` (*Blacky & Browny*) |
| 5 | **Costos Estándar, Variaciones y PUC** | `modules/app_estandar_puc.py` | Hoja estándar (`MPD`, `MOD` con holguras, `TStF + TStV`), comparador **Kardex al Estándar vs. Real** (`1405/7105/2205`), **7 variaciones** y causas (*Guía UNAB · Cía. X*) |

---

## Arquitectura

```mermaid
flowchart TB
    L["Launcher Ejecutivo Suite ERP<br/>main.py / launch_erp.py"] --> M1["1. Recetas, Kardex & CVU<br/>desktop_app.py + engine/*"]
    L --> M2["2. Prorrateo Departamental<br/>modules/app_departamentos.py<br/>engines/departamentos.py"]
    L --> M3["3. Costeo por Procesos (PROM / PEPS)<br/>modules/app_procesos.py<br/>engines/procesos.py"]
    L --> M4["4. Órdenes (OT) & Caso Integral<br/>modules/app_ordenes_integral.py<br/>engines/ordenes_integral.py"]
    L --> M5["5. Costos Estándar & PUC<br/>modules/app_estandar_puc.py<br/>engines/estandar_puc.py"]
```

---

## Instalación y ejecución rápida

```powershell
git clone https://github.com/solcog9719/Cost-Budget-Calculator-Pro.git
cd Cost-Budget-Calculator-Pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Abrir el Launcher Suite ERP (5 Módulos)
.\.venv\Scripts\python.exe main.py

# O abrir directamente el Módulo 1 clásico
.\.venv\Scripts\python.exe desktop_app.py

# Ejecutar todas las pruebas unitarias
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Licencia

Publicado bajo licencia [MIT](LICENSE).
