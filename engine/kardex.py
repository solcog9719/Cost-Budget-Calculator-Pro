"""Purchase book and Weighted Average Kardex (Promedio Ponderado) inventory engine."""

from __future__ import annotations

from typing import Any


def compute_kardex_for_supply(
    supply_name: str,
    movements: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute chronological Weighted Average Kardex ledger for a single supply."""
    filtered = [m for m in movements if str(m.get("supply_name", "")).strip().lower() == supply_name.strip().lower()]
    ordered = sorted(filtered, key=lambda x: (str(x.get("fecha", "")), int(x.get("id", 0))))

    saldo_cant = 0.0
    saldo_valor = 0.0
    cpp = 0.0
    total_in_qty = 0.0
    total_in_val = 0.0
    total_fletes = 0.0
    total_out_qty = 0.0
    total_out_val = 0.0
    shortage_events = 0

    ledger: list[dict[str, Any]] = []
    for mv in ordered:
        mtype = str(mv.get("mov_type", "ENT")).upper()
        qty = max(0.0, float(mv.get("cantidad", 0.0)))
        compras = float(mv.get("compras", 0.0))
        fletes = float(mv.get("fletes", 0.0))
        total_entry = compras + fletes

        in_q = in_u = in_t = 0.0
        out_q = out_u = out_t = 0.0
        alert = ""

        if mtype == "ENT" or (mtype == "AJU" and float(mv.get("sign", 1)) >= 0):
            in_q = qty
            in_t = total_entry if total_entry > 0 else qty * cpp
            in_u = (in_t / in_q) if in_q > 0 else cpp
            saldo_cant += in_q
            saldo_valor += in_t
            cpp = (saldo_valor / saldo_cant) if saldo_cant > 1e-9 else in_u
            total_in_qty += in_q
            total_in_val += in_t
            total_fletes += fletes
        else:
            # Salida / Consumo al Promedio Ponderado vigente (CPP)
            actual_out_qty = min(qty, saldo_cant) if saldo_cant > 1e-9 else 0.0
            if qty > saldo_cant + 1e-9:
                shortage_events += 1
                alert = f"Faltante stock ({qty - max(0.0, saldo_cant):,.2f})"
            out_q = actual_out_qty
            out_u = cpp
            out_t = out_q * cpp
            saldo_cant = max(0.0, saldo_cant - out_q)
            saldo_valor = max(0.0, saldo_valor - out_t)
            if saldo_cant <= 1e-9:
                saldo_cant = 0.0
                saldo_valor = 0.0
            total_out_qty += out_q
            total_out_val += out_t

        ledger.append(
            {
                "id": mv.get("id"),
                "fecha": str(mv.get("fecha", "")),
                "mov_type": mtype,
                "documento": str(mv.get("documento", "")),
                "proveedor": str(mv.get("proveedor", "")),
                "medio_pago": str(mv.get("medio_pago", "efectivo")),
                "in_qty": in_q,
                "in_unit": in_u,
                "in_total": in_t,
                "out_qty": out_q,
                "out_unit": out_u,
                "out_total": out_t,
                "saldo_cant": saldo_cant,
                "cpp": cpp,
                "saldo_valor": saldo_valor,
                "alert": alert,
            }
        )

    return {
        "supply_name": supply_name,
        "ledger": ledger,
        "stock_actual": saldo_cant,
        "cpp_actual": cpp,
        "valor_inventario": saldo_valor,
        "total_in_qty": total_in_qty,
        "total_in_val": total_in_val,
        "total_fletes": total_fletes,
        "total_out_qty": total_out_qty,
        "total_out_val": total_out_val,
        "shortage_events": shortage_events,
    }


def summarize_inventory_and_purchases(
    supplies: list[dict[str, Any]],
    movements: list[dict[str, Any]],
) -> dict[str, Any]:
    """Summarize Kardex balances across all supplies and purchase stats by supplier."""
    seen_names: list[str] = []
    seen_lower: set[str] = set()
    for s in supplies:
        nm = str(s["name"]).strip()
        if nm.lower() not in seen_lower:
            seen_lower.add(nm.lower())
            seen_names.append(nm)
    for m in movements:
        nm = str(m.get("supply_name", "")).strip()
        if nm and nm.lower() not in seen_lower:
            seen_lower.add(nm.lower())
            seen_names.append(nm)

    by_supply: dict[str, dict[str, Any]] = {}
    summary_rows: list[dict[str, Any]] = []
    sup_meta = {str(s["name"]).strip().lower(): s for s in supplies}

    total_inv_value = 0.0
    total_purchases_val = 0.0
    total_purchases_cash = 0.0
    total_purchases_credit = 0.0
    total_fletes = 0.0
    total_cogs_kardex = 0.0

    for nm in seen_names:
        kres = compute_kardex_for_supply(nm, movements)
        by_supply[nm] = kres
        meta = sup_meta.get(nm.lower(), {})
        total_inv_value += kres["valor_inventario"]
        total_purchases_val += kres["total_in_val"]
        total_fletes += kres["total_fletes"]
        total_cogs_kardex += kres["total_out_val"]

        summary_rows.append(
            {
                "supply_name": nm,
                "category": meta.get("category", "ING"),
                "unidad_medida": meta.get("unidad_medida", "Unidad"),
                "stock_actual": kres["stock_actual"],
                "cpp_actual": kres["cpp_actual"],
                "valor_inventario": kres["valor_inventario"],
                "total_comprado": kres["total_in_val"],
                "total_consumido": kres["total_out_val"],
                "costo_catalogo": meta.get("precio_con_error", 0.0),
                "shortage_events": kres["shortage_events"],
            }
        )

    prov_totals: dict[str, dict[str, Any]] = {}
    for m in movements:
        if str(m.get("mov_type", "ENT")).upper() != "ENT":
            continue
        tot = float(m.get("compras", 0.0)) + float(m.get("fletes", 0.0))
        if str(m.get("medio_pago", "efectivo")).lower() == "credito":
            total_purchases_credit += tot
        else:
            total_purchases_cash += tot
        prov = str(m.get("proveedor", "General")).strip() or "General"
        rec = prov_totals.setdefault(prov, {"proveedor": prov, "importe": 0.0, "fletes": 0.0, "compras_count": 0})
        rec["importe"] += tot
        rec["fletes"] += float(m.get("fletes", 0.0))
        rec["compras_count"] += 1

    suppliers_list = sorted(prov_totals.values(), key=lambda x: x["importe"], reverse=True)
    for row in suppliers_list:
        row["distribucion"] = (row["importe"] / total_purchases_val) if total_purchases_val > 0 else 0.0

    return {
        "by_supply": by_supply,
        "summary_rows": summary_rows,
        "suppliers": suppliers_list,
        "total_inventory_value": total_inv_value,
        "total_purchases_val": total_purchases_val,
        "total_purchases_cash": total_purchases_cash,
        "total_purchases_credit": total_purchases_credit,
        "total_fletes": total_fletes,
        "total_cogs_kardex": total_cogs_kardex,
    }
