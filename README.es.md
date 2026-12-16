# Calculadora de Costos y Presupuestos Pro — Contabilidad, Kardex & CVU

🌐 **Idioma:** [English](README.md) | **Español** | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

**Aplicación nativa de escritorio en Python (`Tkinter + Pillow + Matplotlib`)** con base de datos **SQLite** y **selector en vivo de 8 idiomas (`engine/i18n.py`)**, que migra y potencia sistemas de costeo y presupuestos en Excel (`BARRILAZO.xlsm` / `BARRIL_V2`) hacia una suite integral de **Costeo de Productos (con Fotos y Logo del Negocio)**, **Libro de Compras + Kardex Promedio Ponderado**, **Escenarios de Costos y Cantidades**, **Modelo Costo–Volumen–Utilidad (CVU)**, **Sistema Contable (POS + Egresos + Libro Diario)** y **3 Estados Financieros con Dashboard KPI**.

---

## Características principales

- **Identidad del Negocio & Fotos de Productos (`desktop_app.py` + Pillow):**
  - Carga y guarda un **Logo del Negocio** en el encabezado corporativo superior y edita el nombre comercial en cualquier momento.
  - Sube, previsualiza y administra **fotos para cada producto costeado** (almacenadas en `data/media/`, visibles en tarjetas del catálogo y embebidas automáticamente en Excel).
- **Motor de Costeo Unitario (`engine/costing.py`):**
  - Receta desglosada en 5 elementos: **Ingredientes (`ING`)**, **Empaques (`EMQ`)**, **Bebidas (`BD`)**, **Mano de Obra Directa (`MOD`)** por minuto/hora con factor prestacional Colombia (`1.4738`) y **Costos Indirectos (`CIF`)**.
  - Conversión de lote a costo unitario con margen de error/merma (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Modo de precio configurable: **Margen real sobre venta** (`CPT / (1 - m)`) o **Markup sobre costo** (`CPT * (1 + m)`).
  - Prorrateo automático de costos fijos en 8 frecuencias (`semanal`, `quincenal`, `mensual`, `bimestral`, `trimestral`, `cuatrimestral`, `semestral`, `anual`) y selector de días hábiles (`corregido`: `243` días/año vs `exacto_sheets`: `122`).
- **Libro de Compras & Kardex Promedio Ponderado (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - Registro de compras con valor, fletes, proveedor, documento y medio de pago (`efectivo`, `banco`, `credito`).
  - Kardex cronológico **Promedio Ponderado (CPP)** por insumo, descargue automático al registrar ventas en el POS, alertas de stock insuficiente, análisis gráfico por proveedor y botón para sincronizar costos del catálogo desde el CPP vigente.
- **Escenarios y Modelo CVU (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - Simulador de variaciones globales o por insumo en **precios (%)** y **cantidades de receta (%)**, midiendo el impacto en `CPT`, margen real actual y precio sugerido.
  - Modelo **Costo–Volumen–Utilidad (CVU)**: Punto de Equilibrio **Uniproducto** y **Multiproducto ponderado** (`Mensual`, `Quincenal`, `Semanal`), comprobación contable (`Utilidad = $0`), Margen de Seguridad, `GAO`, meta para utilidad deseada y **Curva CVU**.
- **Sistema Contable (`SistemaContableTab` + `engine/accounting.py`):**
  - **POS de Ventas:** Registro por cliente, medio de pago (`efectivo`, `nequi`, `transferencia`, `tarjeta`, `credito`) y descuento automático del Kardex.
  - **Pago de Costos Fijos & Egresos:** Registro manual o causación mensual automática (`Pagado` / `Por Pagar`).
  - **Libro Diario (Partida Doble) & Saldos Iniciales:** Configuración de Caja, Bancos, PPE/Equipos, Depreciación, Deuda y Tasa de Impuestos, verificando `Debe == Haber`.
- **Los 3 Estados Financieros + Dashboard KPI (`EstadosFinancierosTab`):**
  - **1. Estado de Resultados (P&L):** Ventas Brutas → Netas → Costo de Ventas (Kardex CPP) → Utilidad Bruta → Costos Fijos → EBITDA → Depreciación → EBIT → Impuestos → Utilidad Neta.
  - **2. Flujo de Caja:** Saldo Inicial → Entradas Contado/Digital → Salidas Compras + Egresos → Flujo Neto → Saldo Final Caja + Banco.
  - **3. Balance General:** Cuadrado automáticamente a `SUMAS IGUALES = $0.00` integrando Efectivo, Inventario Kardex, CxC, PPE Neto, Proveedores, Gastos por Pagar, Impuestos, Deuda, Capital Social y Utilidad del Ejercicio.
  - **Exportación Excel 9 Hojas (`engine/storage.py`):** Incluye logo del negocio y miniaturas de fotos de productos.

---

## Arquitectura

```mermaid
flowchart LR
    SEED["Datos Semilla BARRILAZO<br/>data/seed_barrilazo.json"] --> DB["SQLite + Almacén Multimedia<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Motor de Costeo y MOD<br/>engine/costing.py"]
    DB --> KAR["Kardex Promedio Ponderado<br/>engine/kardex.py"]
    DB --> SCV["Escenarios y CVU<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Contabilidad y 3 Estados<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Interfaz Escritorio Tkinter + Matplotlib<br/>desktop_app.py (10 Pestañas)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Instalación y ejecución rápida

```powershell
git clone <URL_DEL_REPOSITORIO>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Abrir app de escritorio
.\.venv\Scripts\python.exe desktop_app.py
# O sin consola en Windows (o doble clic en run_app.bat)
.\.venv\Scripts\pythonw.exe desktop_app.py

# Ejecutar pruebas automatizadas
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Documentación técnica detallada

- [Arquitectura, Costeo, MOD y Fotos](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md)
- [Kardex Promedio Ponderado, Escenarios y CVU](docs/KARDEX_Y_CVU.md)
- [Sistema Contable y 3 Estados Financieros](docs/CONTABILIDAD_Y_ESTADOS.md)
- [Guía de Operación del Usuario](docs/GUIA_USUARIO.md)

---

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
