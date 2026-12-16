"""Pure financial costing, labor factor, fixed-cost proration, and break-even formulas."""

from __future__ import annotations

from typing import Any

ELEMENT_CODES: tuple[str, ...] = ("ING", "EMQ", "BD", "MOD", "CIF")

ELEMENT_LABELS: dict[str, str] = {
    "ING": "Ingredientes (MPD)",
    "EMQ": "Empaques (MPI)",
    "BD": "Bebidas",
    "MOD": "Mano de Obra Directa",
    "CIF": "Costos Indirectos (CIF)",
}

SUPPLY_CATEGORIES: tuple[str, ...] = ("ING", "EMQ", "BD")

PRODUCT_CATEGORIES: list[str] = ["Entradas", "Especialidades", "Combos", "Bebidas", "Otros"]

FREQUENCIES: dict[str, float] = {
    "semanal": 360.0 / 7.0 / 12.0,
    "quincenal": 2.0,
    "mensual": 1.0,
    "bimestral": 1.0 / 2.0,
    "trimestral": 1.0 / 3.0,
    "cuatrimestral": 1.0 / 4.0,
    "semestral": 1.0 / 6.0,
    "anual": 1.0 / 12.0,
}

FIXED_COST_TYPES: list[str] = [
    "nomina",
    "servicios publicos",
    "mantenimiento de equipos",
    "limpieza de equipos de cocina",
    "depreciacion de equipos",
    "transporte de equipos",
    "alquileres",
    "otros",
]

DEFAULT_CALENDAR: list[dict[str, Any]] = [
    {"mes": "enero", "dias_totales": 31, "festivos": 2, "fin_semana": 8},
    {"mes": "febrero", "dias_totales": 28, "festivos": 2, "fin_semana": 8},
    {"mes": "marzo", "dias_totales": 31, "festivos": 1, "fin_semana": 9},
    {"mes": "abril", "dias_totales": 30, "festivos": 2, "fin_semana": 8},
    {"mes": "mayo", "dias_totales": 31, "festivos": 2, "fin_semana": 9},
    {"mes": "junio", "dias_totales": 30, "festivos": 3, "fin_semana": 8},
    {"mes": "julio", "dias_totales": 31, "festivos": 1, "fin_semana": 8},
    {"mes": "agosto", "dias_totales": 31, "festivos": 2, "fin_semana": 10},
    {"mes": "septiembre", "dias_totales": 30, "festivos": 0, "fin_semana": 8},
    {"mes": "octubre", "dias_totales": 31, "festivos": 1, "fin_semana": 9},
    {"mes": "noviembre", "dias_totales": 30, "festivos": 2, "fin_semana": 9},
    {"mes": "diciembre", "dias_totales": 31, "festivos": 2, "fin_semana": 8},
]

DEFAULT_PRESTACIONAL: dict[str, float] = {
    "primas": 1.0 / 12.0,
    "vacaciones": 1.0 / 24.0,
    "cesantias": 1.0 / 12.0,
    "intereses_cesantias": (1.0 / 12.0) * 0.12,
    "salud": 0.12,
    "pension": 0.085,
    "arl": 0.01044,
    "caja_compensacion": 0.04,
}


def calc_supply_unit_prices(precio_lote: float, unidades_lote: float, margen_error: float) -> tuple[float, float]:
    """Return (precio_sin_error, precio_con_error) per unit."""
    if unidades_lote <= 0:
        return 0.0, 0.0
    sin_error = float(precio_lote) / float(unidades_lote)
    con_error = sin_error * (1.0 + float(margen_error))
    return sin_error, con_error


def calc_prestacional_factor(params: dict[str, float] | None = None) -> dict[str, float]:
    """Calculate Colombia payroll benefit & social security surcharge factor."""
    p = dict(DEFAULT_PRESTACIONAL)
    if params:
        for k, v in params.items():
            if k in p:
                p[k] = float(v)

    prestaciones = p["primas"] + p["vacaciones"] + p["cesantias"] + p["intereses_cesantias"]
    seguridad_social = p["salud"] + p["pension"] + p["arl"] + p["caja_compensacion"]
    recargo_total = prestaciones + seguridad_social
    factor = 1.0 + recargo_total
    return {
        "prestaciones": prestaciones,
        "seguridad_social": seguridad_social,
        "recargo_total": recargo_total,
        "factor_prestacional": factor,
    }


def calc_workdays_summary(
    calendar_rows: list[dict[str, Any]] | None = None,
    horas_dia: float = 6.0,
    dias_ausencia: float = 0.0,
    empleados: int = 1,
    modo_dias: str = "corregido",
) -> dict[str, Any]:
    """Compute annual/monthly net working hours from calendar table.

    - 'corregido': working_days = dias_totales - festivos - fin_semana (actual business days).
    - 'exacto_sheets': replicates BARRIL_V2 EH = SUM(EF:EG).
    """
    rows = calendar_rows if calendar_rows else DEFAULT_CALENDAR
    monthly_out: list[dict[str, Any]] = []
    acum_horas = 0.0
    total_dias_habiles = 0

    for row in rows:
        tot = int(row.get("dias_totales", 30))
        fest = int(row.get("festivos", 0))
        fds = int(row.get("fin_semana", 8))
        if modo_dias == "exacto_sheets":
            habiles = fest + fds
        else:
            habiles = max(0, tot - fest - fds)
        horas_mes = habiles * float(horas_dia)
        acum_horas += horas_mes
        total_dias_habiles += habiles
        monthly_out.append(
            {
                "mes": str(row.get("mes", "")),
                "dias_totales": tot,
                "festivos": fest,
                "fin_semana": fds,
                "dias_habiles": habiles,
                "horas_mensuales": horas_mes,
                "horas_acumuladas": acum_horas,
            }
        )

    tasa_inasistencia = (float(dias_ausencia) / total_dias_habiles) if total_dias_habiles > 0 else 0.0
    media_mensual = round(acum_horas / 12.0)
    ausencia_mensual = round(float(dias_ausencia) * float(horas_dia) / 12.0)
    media_neta_mensual = max(0.0, float(media_mensual - ausencia_mensual))
    horas_mod_totales = media_neta_mensual * max(1, int(empleados))

    return {
        "meses": monthly_out,
        "dias_habiles_anuales": total_dias_habiles,
        "tasa_inasistencia": tasa_inasistencia,
        "horas_anuales": acum_horas,
        "media_total_mensual": float(media_mensual),
        "ausencia_media_mensual": float(ausencia_mensual),
        "media_neta_mensual": media_neta_mensual,
        "horas_mod_totales": horas_mod_totales,
    }


def calc_labor_hourly_rate(salario: float, horas_mensuales_netas: float, factor_prestacional: float) -> dict[str, float]:
    """Compute hourly and per-minute MOD labor cost without and with benefits factor."""
    if horas_mensuales_netas <= 0:
        return {"valor_hora_sin_factor": 0.0, "valor_hora_con_factor": 0.0, "valor_minuto_con_factor": 0.0}
    sin_factor = float(salario) / float(horas_mensuales_netas)
    con_factor = sin_factor * float(factor_prestacional)
    return {
        "valor_hora_sin_factor": sin_factor,
        "valor_hora_con_factor": con_factor,
        "valor_minuto_con_factor": con_factor / 60.0,
    }


def calc_monthly_fixed_cost(importe: float, frecuencia: str) -> float:
    """Convert a fixed-cost amount by frequency into monthly equivalent (exact BARRIL_V2 logic)."""
    mult = FREQUENCIES.get(str(frecuencia or "mensual").strip().lower(), 1.0)
    return float(importe) * mult


def calc_product_costing(
    items: list[dict[str, Any]],
    margen_objetivo: float,
    pricing_mode: str = "margin",
) -> dict[str, Any]:
    """Aggregate recipe/BOM cost items by element code and compute target selling price."""
    totals = {code: 0.0 for code in ELEMENT_CODES}
    for it in items:
        code = str(it.get("element_type", "ING")).upper()
        if code not in totals:
            code = "ING"
        qty = float(it.get("quantity", 0.0))
        unit_cost = float(it.get("unit_cost", 0.0))
        totals[code] += qty * unit_cost

    cpt = sum(totals.values())
    m = float(margen_objetivo)
    if pricing_mode == "markup":
        precio_venta = cpt / (1.0 - m) if (m < 0 and (1.0 - m) != 0) else cpt * (1.0 + m)
    else:
        capped_m = min(m, 0.99)
        precio_venta = cpt / (1.0 - capped_m) if (1.0 - capped_m) > 0 else cpt

    utilidad = precio_venta - cpt
    margen_real_venta = (utilidad / precio_venta) if precio_venta > 0 else 0.0
    markup_sobre_costo = (utilidad / cpt) if cpt > 0 else 0.0
    shares = {code: (val / cpt if cpt > 0 else 0.0) for code, val in totals.items()}

    return {
        "totales": totals,
        "shares": shares,
        "cpt": cpt,
        "precio_venta": precio_venta,
        "utilidad_unitaria": utilidad,
        "margen_real_venta": margen_real_venta,
        "markup_sobre_costo": markup_sobre_costo,
    }


def calc_sales_budget_and_breakeven(
    lines: list[dict[str, Any]],
    total_fixed_monthly: float,
) -> dict[str, Any]:
    """Compute monthly revenue, variable cost, contribution margin, and break-even point."""
    total_rev = 0.0
    total_var = 0.0
    total_units = 0.0
    enriched: list[dict[str, Any]] = []

    for row in lines:
        qty = max(0.0, float(row.get("qty_monthly", 0.0)))
        price = max(0.0, float(row.get("price", 0.0)))
        var_u = max(0.0, float(row.get("cpt", 0.0)))
        rev = qty * price
        var = qty * var_u
        mc = rev - var
        total_rev += rev
        total_var += var
        total_units += qty
        enriched.append(
            {
                **row,
                "rev": rev,
                "var_cost": var,
                "mc": mc,
                "mc_unit": price - var_u,
            }
        )

    total_mc = total_rev - total_var
    mc_ratio = (total_mc / total_rev) if total_rev > 0 else 0.0
    net_profit = total_mc - float(total_fixed_monthly)
    breakeven_sales = (float(total_fixed_monthly) / mc_ratio) if mc_ratio > 0 else None
    avg_mc_unit = (total_mc / total_units) if total_units > 0 else 0.0
    breakeven_units = (float(total_fixed_monthly) / avg_mc_unit) if avg_mc_unit > 0 else None

    return {
        "lines": enriched,
        "total_units": total_units,
        "total_revenue": total_rev,
        "total_variable_cost": total_var,
        "total_contribution": total_mc,
        "contribution_ratio": mc_ratio,
        "fixed_costs_monthly": float(total_fixed_monthly),
        "net_operating_profit": net_profit,
        "breakeven_revenue": breakeven_sales,
        "breakeven_units": breakeven_units,
    }
