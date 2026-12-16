"""Accounting ledger (sales, fixed-cost payments, journal entries) and 3 Financial Statements."""

from __future__ import annotations

from typing import Any

PAYMENT_METHODS: list[str] = ["efectivo", "nequi", "transferencia", "tarjeta", "credito"]


def build_financial_statements(
    sales: list[dict[str, Any]],
    fixed_payments: list[dict[str, Any]],
    inventory_movements: list[dict[str, Any]],
    kardex_summary: dict[str, Any],
    accounting_cfg: dict[str, Any],
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    """Compute P&L (Estado de Resultados), Cash Flow, Balance Sheet (balanced to $0), Journal & KPIs."""

    def in_range(d: str) -> bool:
        if date_from and d < date_from:
            return False
        if date_to and d > date_to:
            return False
        return True

    sales_f = [s for s in sales if in_range(str(s.get("fecha", "")))]
    payments_f = [p for p in fixed_payments if in_range(str(p.get("fecha", "")))]
    inv_f = [m for m in inventory_movements if in_range(str(m.get("fecha", "")))]

    # 1. Ventas & Tesoreria Entradas
    ventas_brutas = 0.0
    descuentos = 0.0
    ventas_efectivo = 0.0
    ventas_banco = 0.0
    ventas_credito = 0.0
    costo_ventas_teorico = 0.0
    sales_by_product: dict[str, float] = {}
    sales_by_method: dict[str, float] = {}

    for s in sales_f:
        qty = float(s.get("cantidad", 0.0))
        price = float(s.get("precio_unitario", 0.0))
        desc = float(s.get("descuento", 0.0))
        bruto = qty * price
        neto = max(0.0, bruto - desc)
        ventas_brutas += bruto
        descuentos += desc
        costo_ventas_teorico += float(s.get("costo_unitario", 0.0)) * qty

        mp = str(s.get("medio_pago", "efectivo")).strip().lower()
        sales_by_method[mp] = sales_by_method.get(mp, 0.0) + neto
        if mp == "credito":
            ventas_credito += neto
        elif mp == "efectivo":
            ventas_efectivo += neto
        else:
            ventas_banco += neto

        pnm = str(s.get("product_name", "Producto"))
        sales_by_product[pnm] = sales_by_product.get(pnm, 0.0) + neto

    ventas_netas = ventas_brutas - descuentos

    # COGS strictly matched to Kardex exits for accounting balance integrity (sum over all time for Balance Sheet)
    cogs_kardex_total = float(kardex_summary.get("total_cogs_kardex", 0.0))
    if not date_from and not date_to:
        cogs_period = cogs_kardex_total
    else:
        # Filtered period COGS from theoretical/kardex
        cogs_period = sum(
            float(s.get("costo_kardex", 0.0)) for s in sales_f
        ) or min(costo_ventas_teorico, cogs_kardex_total)

    utilidad_bruta = ventas_netas - cogs_period
    margen_bruto = (utilidad_bruta / ventas_netas) if ventas_netas > 0 else 0.0

    # 2. Pago / Causacion de Costos Fijos
    gastos_fijos_total = 0.0
    gastos_pagados_efectivo = 0.0
    gastos_pagados_banco = 0.0
    gastos_por_pagar = 0.0
    gastos_by_cat: dict[str, float] = {}

    for p in payments_f:
        imp = float(p.get("importe", 0.0))
        gastos_fijos_total += imp
        cat = str(p.get("tipo", "otros")).strip()
        gastos_by_cat[cat] = gastos_by_cat.get(cat, 0.0) + imp
        estado = str(p.get("estado", "Pagado")).strip().lower()
        mp = str(p.get("medio_pago", "banco")).strip().lower()
        if "pagar" in estado or mp == "credito":
            gastos_por_pagar += imp
        elif mp == "efectivo":
            gastos_pagados_efectivo += imp
        else:
            gastos_pagados_banco += imp

    ebitda = utilidad_bruta - gastos_fijos_total
    margen_ebitda = (ebitda / ventas_netas) if ventas_netas > 0 else 0.0

    depreciacion = float(accounting_cfg.get("depreciacion_periodo", 50000.0))
    ebit = ebitda - depreciacion
    tasa_tax = float(accounting_cfg.get("tasa_impuestos", 0.19))
    impuestos = max(0.0, ebit) * tasa_tax
    utilidad_neta = ebit - impuestos
    margen_neto = (utilidad_neta / ventas_netas) if ventas_netas > 0 else 0.0

    # 3. Flujo de Caja (Compras al contado + Pagos fijos - Ventas contado)
    compras_efectivo = 0.0
    compras_banco = 0.0
    compras_credito = 0.0
    for m in inv_f:
        if str(m.get("mov_type", "ENT")).upper() != "ENT":
            continue
        tot = float(m.get("compras", 0.0)) + float(m.get("fletes", 0.0))
        mp = str(m.get("medio_pago", "efectivo")).strip().lower()
        if mp == "credito":
            compras_credito += tot
        elif mp == "efectivo":
            compras_efectivo += tot
        else:
            compras_banco += tot

    caja_ini = float(accounting_cfg.get("caja_inicial", 2_000_000.0))
    banco_ini = float(accounting_cfg.get("banco_inicial", 5_000_000.0))
    saldo_inicial_ef = caja_ini + banco_ini

    entradas_ef = ventas_efectivo + ventas_banco
    salidas_compras = compras_efectivo + compras_banco
    salidas_gastos = gastos_pagados_efectivo + gastos_pagados_banco
    salidas_ef = salidas_compras + salidas_gastos
    flujo_neto = entradas_ef - salidas_ef

    saldo_caja_fin = caja_ini + ventas_efectivo - compras_efectivo - gastos_pagados_efectivo
    saldo_banco_fin = banco_ini + ventas_banco - compras_banco - gastos_pagados_banco
    saldo_final_ef = saldo_caja_fin + saldo_banco_fin

    # 4. Balance General (Global cumulative for exact accounting equation)
    # If date filtered, P&L / Cash Flow show period while Balance Sheet computes cumulative position to maintain Sumas Iguales = 0
    if not date_from and not date_to:
        all_sales = sales_f
        all_payments = payments_f
        bs_cash = saldo_final_ef
        bs_cxc = ventas_credito
        bs_cxp_prov = compras_credito
        bs_cxp_gastos = gastos_por_pagar
        bs_tax = impuestos
        bs_net_income = utilidad_neta
        bs_dep_period = depreciacion
    else:
        full_st = build_financial_statements(
            sales, fixed_payments, inventory_movements, kardex_summary, accounting_cfg, None, None
        )
        bs_cash = full_st["cash_flow"]["saldo_final_efectivo"]
        bs_cxc = full_st["balance_sheet"]["cuentas_por_cobrar"]
        bs_cxp_prov = full_st["balance_sheet"]["proveedores_por_pagar"]
        bs_cxp_gastos = full_st["balance_sheet"]["gastos_por_pagar"]
        bs_tax = full_st["balance_sheet"]["impuestos_por_pagar"]
        bs_net_income = full_st["balance_sheet"]["utilidad_ejercicio"]
        bs_dep_period = full_st["income_statement"]["depreciacion"]

    inv_val = float(kardex_summary.get("total_inventory_value", 0.0))
    ppe_bruto = float(accounting_cfg.get("equipos_bruto", 18_000_000.0))
    dep_acum_ini = float(accounting_cfg.get("depreciacion_acum_inicial", 1_200_000.0))
    dep_acum_tot = dep_acum_ini + bs_dep_period
    ppe_neto = ppe_bruto - dep_acum_tot

    activos_corrientes = bs_cash + inv_val + bs_cxc
    activos_no_corrientes = ppe_neto
    activos_totales = activos_corrientes + activos_no_corrientes

    deuda_fin = float(accounting_cfg.get("obligaciones_financieras", 0.0))
    pasivos_corrientes = bs_cxp_prov + bs_cxp_gastos + bs_tax
    pasivos_no_corrientes = deuda_fin
    pasivos_totales = pasivos_corrientes + pasivos_no_corrientes

    capital_social = (caja_ini + banco_ini) + (ppe_bruto - dep_acum_ini) - deuda_fin
    patrimonio_total = capital_social + bs_net_income
    pasivo_mas_patrimonio = pasivos_totales + patrimonio_total
    sumas_iguales = activos_totales - pasivo_mas_patrimonio

    # 5. Libro Diario Resumido (Asientos Partida Doble del periodo)
    journal: list[dict[str, Any]] = []
    if ventas_netas > 0:
        if ventas_efectivo > 0:
            journal.append({"cuenta": "1105 Caja (Efectivo)", "debe": ventas_efectivo, "haber": 0.0, "concepto": "Ventas en efectivo"})
        if ventas_banco > 0:
            journal.append({"cuenta": "1110 Bancos / Nequi", "debe": ventas_banco, "haber": 0.0, "concepto": "Ventas digitales / transferencia"})
        if ventas_credito > 0:
            journal.append({"cuenta": "1305 Clientes (CxC)", "debe": ventas_credito, "haber": 0.0, "concepto": "Ventas a credito"})
        journal.append({"cuenta": "4140 Ingresos Operacionales", "debe": 0.0, "haber": ventas_netas, "concepto": "Ingresos netos por ventas"})
    if cogs_period > 0:
        journal.append({"cuenta": "6140 Costo de Ventas (Kardex)", "debe": cogs_period, "haber": 0.0, "concepto": "Salida de inventario por ventas"})
        journal.append({"cuenta": "1430 Inventarios (CPP)", "debe": 0.0, "haber": cogs_period, "concepto": "Descargue Kardex Promedio Ponderado"})
    if (compras_efectivo + compras_banco + compras_credito) > 0:
        tot_comp = compras_efectivo + compras_banco + compras_credito
        journal.append({"cuenta": "1430 Inventarios (Compras + Fletes)", "debe": tot_comp, "haber": 0.0, "concepto": "Entradas libro de compras"})
        if (compras_efectivo + compras_banco) > 0:
            journal.append({"cuenta": "1105/1110 Caja y Bancos", "debe": 0.0, "haber": compras_efectivo + compras_banco, "concepto": "Pago compras contado"})
        if compras_credito > 0:
            journal.append({"cuenta": "2205 Proveedores Nacionales", "debe": 0.0, "haber": compras_credito, "concepto": "Compras a credito"})
    if gastos_fijos_total > 0:
        journal.append({"cuenta": "51/52 Gastos Operativos y Nomina", "debe": gastos_fijos_total, "haber": 0.0, "concepto": "Causacion costos fijos"})
        if salidas_gastos > 0:
            journal.append({"cuenta": "1105/1110 Caja y Bancos", "debe": 0.0, "haber": salidas_gastos, "concepto": "Pago costos fijos"})
        if gastos_por_pagar > 0:
            journal.append({"cuenta": "2335 Costos y Gastos por Pagar", "debe": 0.0, "haber": gastos_por_pagar, "concepto": "Gastos pendientes de pago"})
    if depreciacion > 0:
        journal.append({"cuenta": "5160 Gasto Depreciacion", "debe": depreciacion, "haber": 0.0, "concepto": "Depreciacion equipos"})
        journal.append({"cuenta": "1592 Depreciacion Acumulada", "debe": 0.0, "haber": depreciacion, "concepto": "Ajuste PPE"})
    if impuestos > 0:
        journal.append({"cuenta": "5405 Impuesto de Renta", "debe": impuestos, "haber": 0.0, "concepto": "Provision renta estimada"})
        journal.append({"cuenta": "2404 Impuestos por Pagar", "debe": 0.0, "haber": impuestos, "concepto": "Pasivo fiscal estimado"})

    # 6. KPIs de los 3 Estados Financieros
    razon_corriente = (activos_corrientes / pasivos_corrientes) if pasivos_corrientes > 0 else None
    capital_trabajo_neto = activos_corrientes - pasivos_corrientes
    endeudamiento = (pasivos_totales / activos_totales) if activos_totales > 0 else 0.0
    roa = (bs_net_income / activos_totales) if activos_totales > 0 else 0.0
    roe = (bs_net_income / patrimonio_total) if patrimonio_total != 0 else 0.0

    return {
        "income_statement": {
            "ventas_brutas": ventas_brutas,
            "descuentos": descuentos,
            "ventas_netas": ventas_netas,
            "costo_ventas": cogs_period,
            "costo_ventas_teorico_receta": costo_ventas_teorico,
            "utilidad_bruta": utilidad_bruta,
            "margen_bruto": margen_bruto,
            "gastos_fijos": gastos_fijos_total,
            "gastos_by_cat": gastos_by_cat,
            "ebitda": ebitda,
            "margen_ebitda": margen_ebitda,
            "depreciacion": depreciacion,
            "ebit": ebit,
            "impuestos": impuestos,
            "utilidad_neta": utilidad_neta,
            "margen_neto": margen_neto,
        },
        "cash_flow": {
            "saldo_inicial_efectivo": saldo_inicial_ef,
            "ventas_efectivo": ventas_efectivo,
            "ventas_banco": ventas_banco,
            "ventas_credito": ventas_credito,
            "entradas_totales": entradas_ef,
            "salidas_compras": salidas_compras,
            "salidas_gastos": salidas_gastos,
            "salidas_totales": salidas_ef,
            "flujo_neto": flujo_neto,
            "saldo_caja_fin": saldo_caja_fin,
            "saldo_banco_fin": saldo_banco_fin,
            "saldo_final_efectivo": saldo_final_ef,
        },
        "balance_sheet": {
            "efectivo": bs_cash,
            "inventarios_kardex": inv_val,
            "cuentas_por_cobrar": bs_cxc,
            "activos_corrientes": activos_corrientes,
            "ppe_bruto": ppe_bruto,
            "depreciacion_acumulada": dep_acum_tot,
            "activos_no_corrientes": activos_no_corrientes,
            "activos_totales": activos_totales,
            "proveedores_por_pagar": bs_cxp_prov,
            "gastos_por_pagar": bs_cxp_gastos,
            "impuestos_por_pagar": bs_tax,
            "pasivos_corrientes": pasivos_corrientes,
            "obligaciones_financieras": deuda_fin,
            "pasivos_no_corrientes": pasivos_no_corrientes,
            "pasivos_totales": pasivos_totales,
            "capital_social": capital_social,
            "utilidad_ejercicio": bs_net_income,
            "patrimonio_total": patrimonio_total,
            "pasivo_mas_patrimonio": pasivo_mas_patrimonio,
            "sumas_iguales": sumas_iguales,
        },
        "journal": journal,
        "sales_by_product": sorted(sales_by_product.items(), key=lambda kv: kv[1], reverse=True),
        "sales_by_method": sales_by_method,
        "kpis": {
            "orders_count": len(sales_f),
            "avg_ticket": (ventas_netas / len(sales_f)) if sales_f else 0.0,
            "razon_corriente": razon_corriente,
            "capital_trabajo_neto": capital_trabajo_neto,
            "endeudamiento": endeudamiento,
            "roa": roa,
            "roe": roe,
        },
    }
