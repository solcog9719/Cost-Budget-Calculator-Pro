"""Sensitivity scenarios (cost & recipe quantities) and Cost-Volume-Profit (CVU) engine."""

from __future__ import annotations

from typing import Any

from engine.costing import calc_product_costing

CVU_PERIOD_FACTORS: dict[str, float] = {
    "Mensual": 1.0,
    "Quincenal": 0.5,
    "Semanal": 0.25,
}


def simulate_cost_quantity_scenarios(
    products: list[dict[str, Any]],
    price_deltas: dict[str, dict[str, float]] | None = None,
    qty_deltas: dict[str, dict[str, float]] | None = None,
    global_price_pct: float = 0.0,
    global_qty_pct: float = 0.0,
    pricing_mode: str = "margin",
) -> dict[str, Any]:
    """Simulate variations in ingredient prices and/or recipe quantities across all products.

    price_deltas / qty_deltas map lowercase item_name -> {"pct": float, "abs": float}.
    """
    p_map = {k.strip().lower(): v for k, v in (price_deltas or {}).items()}
    q_map = {k.strip().lower(): v for k, v in (qty_deltas or {}).items()}

    results: list[dict[str, Any]] = []
    for prod in products:
        sim_items: list[dict[str, Any]] = []
        for it in prod.get("items", []):
            key = str(it.get("item_name", "")).strip().lower()
            base_qty = float(it.get("quantity", 0.0))
            base_uc = float(it.get("unit_cost", 0.0))

            # Price adjustment
            pd = p_map.get(key, {})
            p_abs = float(pd.get("abs", 0.0))
            p_pct = float(pd.get("pct", 0.0)) + float(global_price_pct)
            if abs(p_abs) > 1e-12:
                new_uc = max(0.0, base_uc + p_abs)
            else:
                new_uc = max(0.0, base_uc * (1.0 + p_pct))

            # Quantity adjustment
            qd = q_map.get(key, {})
            q_abs = float(qd.get("abs", 0.0))
            q_pct = float(qd.get("pct", 0.0)) + float(global_qty_pct)
            if abs(q_abs) > 1e-12:
                new_qty = max(0.0, base_qty + q_abs)
            else:
                new_qty = max(0.0, base_qty * (1.0 + q_pct))

            sim_items.append({**it, "quantity": new_qty, "unit_cost": new_uc})

        base_cpt = float(prod.get("cpt", 0.0))
        base_price = float(prod.get("precio_venta", 0.0))
        base_margin_real = float(prod.get("margen_real_venta", 0.0))
        target_m = float(prod.get("margen_objetivo", 0.30))

        sim_res = calc_product_costing(sim_items, target_m, pricing_mode=pricing_mode)
        sim_cpt = sim_res["cpt"]
        delta_cpt = sim_cpt - base_cpt
        delta_cpt_pct = (delta_cpt / base_cpt) if base_cpt > 0 else 0.0

        # New margin keeping current selling price unchanged
        new_profit_at_old_price = base_price - sim_cpt
        new_margin_at_old_price = (new_profit_at_old_price / base_price) if base_price > 0 else 0.0

        results.append(
            {
                "id": prod.get("id"),
                "name": prod["name"],
                "category": prod["category"],
                "cpt_base": base_cpt,
                "cpt_escenario": sim_cpt,
                "delta_cpt": delta_cpt,
                "delta_cpt_pct": delta_cpt_pct,
                "precio_actual": base_price,
                "precio_sugerido": sim_res["precio_venta"],
                "margen_base": base_margin_real,
                "margen_escenario": new_margin_at_old_price,
                "delta_margen": new_margin_at_old_price - base_margin_real,
                "utilidad_escenario": new_profit_at_old_price,
            }
        )

    avg_delta_pct = sum(r["delta_cpt_pct"] for r in results) / len(results) if results else 0.0
    avg_margin_base = sum(r["margen_base"] for r in results) / len(results) if results else 0.0
    avg_margin_esc = sum(r["margen_escenario"] for r in results) / len(results) if results else 0.0

    return {
        "rows": results,
        "avg_delta_cpt_pct": avg_delta_pct,
        "avg_margin_base": avg_margin_base,
        "avg_margin_escenario": avg_margin_esc,
    }


def compute_cvu_model(
    products: list[dict[str, Any]],
    fixed_costs_monthly: float,
    period_label: str = "Mensual",
    target_profit: float = 0.0,
) -> dict[str, Any]:
    """Full Cost-Volume-Profit (CVU) model: uniproduct, multiproduct, verification, GAO, and curve."""
    factor = CVU_PERIOD_FACTORS.get(period_label, 1.0)
    cf = float(fixed_costs_monthly) * factor

    total_qty = sum(max(0.0, float(p.get("planned_monthly_qty", 0.0)) * factor) for p in products)
    uniproduct_rows: list[dict[str, Any]] = []
    multiproduct_rows: list[dict[str, Any]] = []

    weighted_mc_unit = 0.0
    total_rev = 0.0
    total_var = 0.0

    for p in products:
        qty = max(0.0, float(p.get("planned_monthly_qty", 0.0)) * factor)
        price = max(0.0, float(p.get("precio_venta", 0.0)))
        cpt = max(0.0, float(p.get("cpt", 0.0)))
        mc_u = price - cpt
        mc_pct = (mc_u / price) if price > 0 else 0.0

        pe_u_uni = (cf / mc_u) if mc_u > 0 else None
        pe_p_uni = (cf / mc_pct) if mc_pct > 0 else None

        uniproduct_rows.append(
            {
                "id": p.get("id"),
                "name": p["name"],
                "category": p["category"],
                "precio": price,
                "cpt": cpt,
                "mc_unit": mc_u,
                "mc_pct": mc_pct,
                "pe_unidades": pe_u_uni,
                "pe_pesos": pe_p_uni,
            }
        )

        share = (qty / total_qty) if total_qty > 0 else (1.0 / len(products) if products else 0.0)
        weighted_mc_unit += share * mc_u
        total_rev += qty * price
        total_var += qty * cpt

    total_mc = total_rev - total_var
    mc_ratio = (total_mc / total_rev) if total_rev > 0 else 0.0
    pe_total_units = (cf / weighted_mc_unit) if weighted_mc_unit > 0 else 0.0
    target_total_units = ((cf + max(0.0, float(target_profit))) / weighted_mc_unit) if weighted_mc_unit > 0 else 0.0

    pe_total_rev_check = 0.0
    pe_total_var_check = 0.0

    for p in products:
        qty = max(0.0, float(p.get("planned_monthly_qty", 0.0)) * factor)
        price = max(0.0, float(p.get("precio_venta", 0.0)))
        cpt = max(0.0, float(p.get("cpt", 0.0)))
        mc_u = price - cpt
        share = (qty / total_qty) if total_qty > 0 else (1.0 / len(products) if products else 0.0)

        pe_u_prod = share * pe_total_units
        target_u_prod = share * target_total_units
        rev_pe = pe_u_prod * price
        var_pe = pe_u_prod * cpt
        pe_total_rev_check += rev_pe
        pe_total_var_check += var_pe

        multiproduct_rows.append(
            {
                "name": p["name"],
                "category": p["category"],
                "qty_plan": qty,
                "share": share,
                "mc_unit": mc_u,
                "pe_unidades": pe_u_prod,
                "pe_pesos": rev_pe,
                "meta_unidades_utilidad": target_u_prod,
            }
        )

    pe_mc_check = pe_total_rev_check - pe_total_var_check
    pe_profit_check = pe_mc_check - cf

    operating_profit = total_mc - cf
    safety_margin_pesos = total_rev - pe_total_rev_check
    safety_margin_pct = (safety_margin_pesos / total_rev) if total_rev > 0 else 0.0
    gao = (total_mc / operating_profit) if abs(operating_profit) > 1e-6 else None
    gao_cf = (total_mc / cf) if cf > 0 else 0.0

    target_rev_needed = ((cf + max(0.0, float(target_profit))) / mc_ratio) if mc_ratio > 0 else 0.0

    # CVU chart curve from 0 to 2x max(pe, plan)
    avg_price_mix = (total_rev / total_qty) if total_qty > 0 else (
        sum(float(p.get("precio_venta", 0.0)) for p in products) / len(products) if products else 0.0
    )
    avg_var_mix = (total_var / total_qty) if total_qty > 0 else (
        sum(float(p.get("cpt", 0.0)) for p in products) / len(products) if products else 0.0
    )
    max_x = max(pe_total_units * 1.9, total_qty * 1.4, 20.0)
    steps = 12
    curve_x = [max_x * i / steps for i in range(steps + 1)]
    curve_rev = [x * avg_price_mix for x in curve_x]
    curve_var = [x * avg_var_mix for x in curve_x]
    curve_fixed = [cf for _ in curve_x]
    curve_total_cost = [cf + x * avg_var_mix for x in curve_x]

    return {
        "period_label": period_label,
        "fixed_costs": cf,
        "uniproduct": uniproduct_rows,
        "multiproduct": multiproduct_rows,
        "total_qty_plan": total_qty,
        "weighted_mc_unit": weighted_mc_unit,
        "mc_ratio": mc_ratio,
        "total_revenue": total_rev,
        "total_variable_cost": total_var,
        "total_contribution": total_mc,
        "operating_profit": operating_profit,
        "pe_total_units": pe_total_units,
        "pe_total_revenue": pe_total_rev_check,
        "pe_total_variable": pe_total_var_check,
        "pe_mc_check": pe_mc_check,
        "pe_profit_check": pe_profit_check,
        "safety_margin_pesos": safety_margin_pesos,
        "safety_margin_pct": safety_margin_pct,
        "gao": gao,
        "gao_cf": gao_cf,
        "target_profit": float(target_profit),
        "target_total_units": target_total_units,
        "target_revenue_needed": target_rev_needed,
        "curve_x": curve_x,
        "curve_rev": curve_rev,
        "curve_var": curve_var,
        "curve_fixed": curve_fixed,
        "curve_total_cost": curve_total_cost,
    }
