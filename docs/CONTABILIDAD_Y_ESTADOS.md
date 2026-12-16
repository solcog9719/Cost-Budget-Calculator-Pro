# Sistema Contable y Los 3 Estados Financieros

Documentación del módulo contable y los estados financieros (`engine/accounting.py` y `ui_contable_estados.py`).

---

## 1. Flujo Contable Operativo (`SistemaContableTab`)

El módulo centraliza tres frentes conectados por partida doble:

1. **Registro de Ventas (POS):**
   - Campos: `fecha`, `cliente`, `medio_pago` (`efectivo`, `nequi`, `transferencia`, `tarjeta`, `credito`), `producto`, `cantidad`, `precio_unitario`, `descuento`.
   - Efecto contable:
     - `efectivo` ingresa a **Caja**.
     - `nequi`, `transferencia` y `tarjeta` ingresan a **Bancos / Nequi**.
     - `credito` registra saldo en **Cuentas por Cobrar (Clientes)**.
   - Efecto inventario: si está activo *"Descontar receta del Kardex (CPP)"*, genera las salidas `SAL` correspondientes en `inventory_movements`.
2. **Pago de Costos Fijos & Egresos:**
   - Registra pagos efectivos (`Pagado` en efectivo o banco) o causaciones pendientes (`Por Pagar`).
   - Botón **Causar Costos Fijos del Mes** para contabilizar en un clic todos los gastos fijos del catálogo.
3. **Saldos Iniciales & Libro Diario:**
   - Permite configurar `caja_inicial`, `banco_inicial`, `equipos_bruto`, `depreciacion_acum_inicial`, `depreciacion_periodo`, `obligaciones_financieras` y `tasa_impuestos`.
   - Genera automáticamente los asientos contables resumidos (`Debe == Haber`).

---

## 2. Los 3 Estados Financieros (`build_financial_statements`)

### 1. Estado de Resultados (P&L)
- `Ventas Brutas - Descuentos = Ventas Netas`
- `Ventas Netas - Costo de Ventas (Kardex CPP) = Utilidad Bruta`
- `Utilidad Bruta - Costos Fijos & Nomina = EBITDA`
- `EBITDA - Depreciacion PPE = EBIT (Utilidad Operativa)`
- `EBIT - Impuesto de Renta Estimado = Utilidad Neta del Periodo`

### 2. Flujo de Caja (Tesorería)
- `Saldo Inicial Efectivo = Caja Inicial + Banco Inicial`
- `(+) Cobros de Ventas en Efectivo y Digital/Banco`
- `(-) Salidas por Compras de Contado (Compras + Fletes)`
- `(-) Salidas por Pago de Costos Fijos`
- `(=) Saldo Final Efectivo = Saldo Caja Final + Saldo Banco Final`

### 3. Balance General (Cuadre Exacto `$0.00`)
- **Activos:** `Efectivo y Equivalentes` + `Inventarios (Kardex CPP)` + `Cuentas por Cobrar` + `(PPE Bruto - Depreciacion Acumulada)`
- **Pasivos:** `Proveedores por Pagar` + `Costos Fijos por Pagar` + `Impuestos por Pagar` + `Obligaciones Financieras`
- **Patrimonio:** `Capital Social Inicial` + `Utilidad del Ejercicio`
- **Validación:** $\text{SUMAS IGUALES} = \text{Total Activos} - (\text{Total Pasivos} + \text{Total Patrimonio}) = \$0.00$.

---

## 3. KPIs del Dashboard Financiero

- **Rentabilidad:** `Margen Bruto %`, `Margen EBITDA %`, `Margen Neto %`, `ROA`, `ROE`.
- **Liquidez & Solvencia:** `Capital de Trabajo Neto (AC - PC)`, `Razón Corriente (AC / PC)`, `Endeudamiento (Pasivo / Activo)`.
- **Operación:** `Pedidos`, `Ticket Promedio`, `Saldo Final Efectivo`, `Valor Inventario Kardex`.
