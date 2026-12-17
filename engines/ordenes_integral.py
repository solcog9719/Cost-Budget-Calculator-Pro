# -*- coding: utf-8 -*-
"""Motor 4: Órdenes de Producción (OT) y Caso Integral de Acumulación de Costos.

Integra:
- Kardex MPD (Promedio Ponderado Móvil y PEPS/FIFO) con costos vinculados
  (flete, seguro) y descuentos comerciales (%).
- Planilla de Mano de Obra (Fija por jornal/sueldo, Destajo por unidad,
  Asignación familiar) y Cargas Sociales por régimen país (Perú 44.5833%,
  Colombia 46.83% o Personalizado).
- CIF Real (MPI + MOI + Otros CIF con prorrateo % Producción / Adm / Ventas)
  vs. CIF Aplicado a Órdenes de Producción (Tasa CIF predeterminada) con
  cálculo de Sub/Sobreaplicación.
- Modo Caso Integral (lote único tipo BLACKY y BROWNY S.A.C.) y Modo
  Órdenes de Producción múltiples (OT-001, OT-002, ...).
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill

REGIMENES_LABORALES: dict[str, dict[str, Any]] = {
    "PERU": {
        "nombre": "Perú (44.58%)",
        "moneda": "S/.",
        "cargas": [
            {"concepto": "Vacaciones (1/12)", "pct": 1.0 / 12.0},
            {"concepto": "CTS (1/12)", "pct": 1.0 / 12.0},
            {"concepto": "Gratificaciones (2/12)", "pct": 2.0 / 12.0},
            {"concepto": "EsSalud", "pct": 0.09},
            {"concepto": "SENATI", "pct": 0.0075},
            {"concepto": "SCTR / Accidente Trabajo", "pct": 0.015},
        ],
    },
    "COLOMBIA": {
        "nombre": "Colombia (~46.83%)",
        "moneda": "$",
        "cargas": [
            {"concepto": "Salud + Pensión + ARL + Caja", "pct": 0.2502},
            {"concepto": "Prima + Cesantías + Int. Cesantías + Vacaciones", "pct": 0.2181},
        ],
    },
    "PERSONALIZADO": {
        "nombre": "Personalizado",
        "moneda": "$",
        "cargas": [
            {"concepto": "Cargas Sociales Totales", "pct": 0.35},
        ],
    },
}


def default_blacky_browny_case() -> dict[str, Any]:
    """Caso Integral BLACKY y BROWNY S.A.C. + órdenes ejemplo para Modo OT."""
    return {
        "nombre": "BLACKY y BROWNY S.A.C. — Caso Integral & Órdenes",
        "modo": "INTEGRAL",  # INTEGRAL | ORDENES
        "regimen": "PERU",
        "moneda": "S/.",
        "tasa_cargas_override": None,  # float opcional si elige PERSONALIZADO
        "metodo_kardex": "PROMEDIO",  # PROMEDIO | PEPS
        "dias_proceso": 30,
        "unidades_producidas": 67_000.0,
        "unidades_vendidas": 63_000.0,  # corregible a 63,200 si se desea replicar el texto A11
        "precio_venta_unit": 4.20,
        "asignacion_fam_monto": 93.0,
        "pep_inicial": 0.0,
        "pep_final": 0.0,
        "kardex_movimientos": [
            {"fecha": "2021-06-01", "tipo": "SALDO_INICIAL", "detalle": "Saldo inicial MPD", "cantidad": 18_300.0, "costo_total_base": 28_000.0, "flete_unit": 0.0, "seguro_unit": 0.0, "descuento_pct": 0.0, "ot": "GENERAL"},
            {"fecha": "2021-06-04", "tipo": "COMPRA", "detalle": "Compra MPD 04/06 (con flete y seguro)", "cantidad": 12_800.0, "cu_base": 1.60, "flete_unit": 0.50, "seguro_unit": 0.20, "descuento_pct": 0.0, "ot": "ALMACEN"},
            {"fecha": "2021-06-09", "tipo": "SALIDA", "detalle": "Requisición Planta #1", "cantidad": 27_500.0, "ot": "OT-101"},
            {"fecha": "2021-06-15", "tipo": "COMPRA", "detalle": "Compra MPD 15/06", "cantidad": 7_000.0, "cu_base": 2.40, "flete_unit": 0.0, "seguro_unit": 0.0, "descuento_pct": 0.0, "ot": "ALMACEN"},
            {"fecha": "2021-06-22", "tipo": "COMPRA", "detalle": "Compra MPD 22/06 (8% dcto.)", "cantidad": 14_000.0, "cu_base": 3.00, "flete_unit": 0.0, "seguro_unit": 0.0, "descuento_pct": 0.08, "ot": "ALMACEN"},
            {"fecha": "2021-06-28", "tipo": "SALIDA", "detalle": "Requisición Planta #2", "cantidad": 20_400.0, "ot": "OT-102"},
        ],
        "planilla": [
            {"concepto": "Obreros MOD Fijos (6 x 30d x S/38)", "area": "MOD", "modalidad": "FIJO_JORNAL", "personas": 6, "jornal_diario": 38.0, "destajo_tarifa": 0.0, "con_hijos": 6, "sueldo_total": 0.0, "ot": "OT-101"},
            {"concepto": "Obreros MOD Destajo (4 x 0.016 x 67,000u)", "area": "MOD", "modalidad": "DESTAJO", "personas": 4, "jornal_diario": 0.0, "destajo_tarifa": 0.016, "con_hijos": 4, "sueldo_total": 0.0, "ot": "OT-102"},
            {"concepto": "Empleados Planta (MOI)", "area": "MOI", "modalidad": "MENSUAL", "personas": 10, "sueldo_total": 10_400.0, "con_hijos": 1, "ot": "GENERAL"},
            {"concepto": "Personal Administración", "area": "ADM", "modalidad": "MENSUAL", "personas": 6, "sueldo_total": 9_600.0, "con_hijos": 1, "ot": "GENERAL"},
            {"concepto": "Personal Ventas", "area": "VTAS", "modalidad": "MENSUAL", "personas": 5, "sueldo_total": 7_900.0, "con_hijos": 1, "ot": "GENERAL"},
        ],
        "mpi_inicial": 4_500.0,
        "mpi_compras": 12_500.0,
        "mpi_final": 4_700.0,
        "gastos_compartidos": [
            {"concepto": "Alquiler de fábrica", "monto": 6_000.0, "pct_prod": 1.0, "pct_adm": 0.0, "pct_vtas": 0.0},
            {"concepto": "Seguro de fábrica", "monto": 400.0, "pct_prod": 1.0, "pct_adm": 0.0, "pct_vtas": 0.0},
            {"concepto": "Luz trifásica planta", "monto": 900.0, "pct_prod": 1.0, "pct_adm": 0.0, "pct_vtas": 0.0},
            {"concepto": "Luz, agua y teléfono compartido", "monto": 1_500.0, "pct_prod": 0.60, "pct_adm": 0.15, "pct_vtas": 0.25},
            {"concepto": "Depreciación equipos planta", "monto": 1_800.0, "pct_prod": 1.0, "pct_adm": 0.0, "pct_vtas": 0.0},
            {"concepto": "Depreciación muebles y enseres", "monto": 400.0, "pct_prod": 0.45, "pct_adm": 0.35, "pct_vtas": 0.20},
            {"concepto": "Alquiler oficina administrativa", "monto": 3_000.0, "pct_prod": 0.0, "pct_adm": 0.60, "pct_vtas": 0.40},
            {"concepto": "Publicidad y marketing", "monto": 1_600.0, "pct_prod": 0.0, "pct_adm": 0.0, "pct_vtas": 1.0},
        ],
        # Configuración específica para Modo Órdenes de Producción (OT)
        "base_cif_pred": "MOD",  # MOD | MPD | HORAS | UNIDADES
        "tasa_cif_predeterminada": 2.15,  # por S/1 de MOD o por hora/unidad
        "ordenes": [
            {"codigo": "OT-101", "cliente": "Distribuidora Norte SAC", "producto": "Lote Estándar A", "unidades": 40_000.0, "horas_mod": 1_440.0, "estado": "TERMINADA_VENDIDA", "precio_venta_u": 4.20},
            {"codigo": "OT-102", "cliente": "Comercial Sur EIRL", "producto": "Lote Especial B", "unidades": 27_000.0, "horas_mod": 960.0, "estado": "TERMINADA_STOCK", "precio_venta_u": 4.35},
        ],
    }


def solve_kardex(movimientos: list[dict[str, Any]], metodo: str = "PROMEDIO") -> dict[str, Any]:
    """Valoriza el Kardex MPD por Promedio Ponderado Móvil o PEPS/FIFO."""
    metodo = metodo.upper()
    saldo_qty = 0.0
    saldo_val = 0.0
    capas_peps: deque[list[float]] = deque()  # [qty, cu]

    filas: list[dict[str, Any]] = []
    tot_consumo_qty = 0.0
    tot_consumo_val = 0.0
    consumo_por_ot: dict[str, float] = {}

    for mv in movimientos:
        tipo = str(mv.get("tipo", "COMPRA")).upper()
        qty = float(mv.get("cantidad", 0.0) or 0.0)
        ot = str(mv.get("ot", "GENERAL") or "GENERAL")

        if tipo == "SALDO_INICIAL":
            base_tot = float(mv.get("costo_total_base", 0.0) or 0.0)
            cu_in = base_tot / qty if qty > 0 else float(mv.get("cu_base", 0.0) or 0.0)
            val = base_tot if base_tot > 0 else qty * cu_in
            saldo_qty += qty
            saldo_val += val
            if qty > 0:
                capas_peps.append([qty, val / qty])
            filas.append({
                "fecha": mv.get("fecha", ""), "tipo": tipo, "detalle": mv.get("detalle", ""),
                "ot": ot, "ent_qty": qty, "ent_cu": val / qty if qty > 0 else 0.0, "ent_tot": val,
                "sal_qty": 0.0, "sal_cu": 0.0, "sal_tot": 0.0,
                "saldo_qty": saldo_qty, "saldo_cu": saldo_val / saldo_qty if saldo_qty > 0 else 0.0, "saldo_tot": saldo_val,
            })

        elif tipo == "COMPRA":
            cu_base = float(mv.get("cu_base", 0.0) or 0.0)
            flete_u = float(mv.get("flete_unit", 0.0) or 0.0)
            seguro_u = float(mv.get("seguro_unit", 0.0) or 0.0)
            dcto = float(mv.get("descuento_pct", 0.0) or 0.0)
            cu_neto = cu_base * (1.0 - dcto) + flete_u + seguro_u
            val = qty * cu_neto
            saldo_qty += qty
            saldo_val += val
            if qty > 0:
                capas_peps.append([qty, cu_neto])
            filas.append({
                "fecha": mv.get("fecha", ""), "tipo": tipo, "detalle": mv.get("detalle", ""),
                "ot": ot, "ent_qty": qty, "ent_cu": cu_neto, "ent_tot": val,
                "sal_qty": 0.0, "sal_cu": 0.0, "sal_tot": 0.0,
                "saldo_qty": saldo_qty, "saldo_cu": saldo_val / saldo_qty if saldo_qty > 0 else 0.0, "saldo_tot": saldo_val,
            })

        elif tipo == "SALIDA":
            req = min(qty, saldo_qty) if saldo_qty > 0 else 0.0
            if metodo == "PEPS":
                rem = req
                val_salida = 0.0
                while rem > 1e-9 and capas_peps:
                    c_qty, c_cu = capas_peps[0]
                    take = min(rem, c_qty)
                    val_salida += take * c_cu
                    c_qty -= take
                    rem -= take
                    if c_qty <= 1e-9:
                        capas_peps.popleft()
                    else:
                        capas_peps[0][0] = c_qty
                cu_salida = val_salida / req if req > 0 else 0.0
                saldo_qty -= req
                saldo_val = max(saldo_val - val_salida, 0.0)
            else:
                cu_salida = saldo_val / saldo_qty if saldo_qty > 0 else 0.0
                val_salida = req * cu_salida
                saldo_qty -= req
                saldo_val = max(saldo_val - val_salida, 0.0)

            tot_consumo_qty += req
            tot_consumo_val += val_salida
            consumo_por_ot[ot] = consumo_por_ot.get(ot, 0.0) + val_salida

            filas.append({
                "fecha": mv.get("fecha", ""), "tipo": tipo, "detalle": mv.get("detalle", ""),
                "ot": ot, "ent_qty": 0.0, "ent_cu": 0.0, "ent_tot": 0.0,
                "sal_qty": req, "sal_cu": cu_salida, "sal_tot": val_salida,
                "saldo_qty": saldo_qty, "saldo_cu": saldo_val / saldo_qty if saldo_qty > 0 else 0.0, "saldo_tot": saldo_val,
            })

    return {
        "metodo": metodo,
        "filas": filas,
        "consumo_total_qty": tot_consumo_qty,
        "consumo_total_val": tot_consumo_val,
        "saldo_final_qty": saldo_qty,
        "saldo_final_val": saldo_val,
        "consumo_por_ot": consumo_por_ot,
    }


def solve_ordenes_integral(data: dict[str, Any]) -> dict[str, Any]:
    """Calcula el flujo integral y, además, el detalle por Órdenes de Producción."""
    reg_code = str(data.get("regimen", "PERU")).upper()
    reg_info = REGIMENES_LABORALES.get(reg_code, REGIMENES_LABORALES["PERU"])
    if reg_code == "PERSONALIZADO" and data.get("tasa_cargas_override") is not None:
        tasa_cargas = float(data["tasa_cargas_override"])
    else:
        tasa_cargas = sum(c["pct"] for c in reg_info["cargas"])

    dias = float(data.get("dias_proceso", 30) or 30)
    uds_prod = float(data.get("unidades_producidas", 0.0) or 0.0)
    uds_vend = float(data.get("unidades_vendidas", 0.0) or 0.0)
    precio_vta = float(data.get("precio_venta_unit", 0.0) or 0.0)
    asig_fam_u = float(data.get("asignacion_fam_monto", 93.0) or 0.0)

    # 1. Kardex MPD
    kardex = solve_kardex(data.get("kardex_movimientos", []), data.get("metodo_kardex", "PROMEDIO"))
    mpd_total = kardex["consumo_total_val"]

    # 2. Planilla Mano de Obra
    planilla_det: list[dict[str, Any]] = []
    totales_mo = {"MOD": 0.0, "MOI": 0.0, "ADM": 0.0, "VTAS": 0.0}
    mod_por_ot: dict[str, float] = {}

    for p in data.get("planilla", []):
        area = str(p.get("area", "MOD")).upper()
        modalidad = str(p.get("modalidad", "MENSUAL")).upper()
        personas = float(p.get("personas", 0) or 0)
        con_hijos = float(p.get("con_hijos", 0) or 0)
        ot = str(p.get("ot", "GENERAL") or "GENERAL")

        if modalidad == "FIJO_JORNAL":
            rem_base = personas * dias * float(p.get("jornal_diario", 0.0) or 0.0)
        elif modalidad == "DESTAJO":
            rem_base = personas * float(p.get("destajo_tarifa", 0.0) or 0.0) * uds_prod
        else:
            rem_base = float(p.get("sueldo_total", 0.0) or 0.0)

        asig_fam = con_hijos * asig_fam_u
        subtotal = rem_base + asig_fam
        cargas = subtotal * tasa_cargas
        total = subtotal + cargas

        if area in totales_mo:
            totales_mo[area] += total
        if area == "MOD":
            mod_por_ot[ot] = mod_por_ot.get(ot, 0.0) + total

        planilla_det.append({
            "concepto": p.get("concepto", ""),
            "area": area,
            "modalidad": modalidad,
            "ot": ot,
            "rem_base": rem_base,
            "asig_fam": asig_fam,
            "subtotal": subtotal,
            "cargas": cargas,
            "total": total,
        })

    # 3. CIF Real y Gastos Operativos Prorrateados
    mpi_consumo = (
        float(data.get("mpi_inicial", 0.0) or 0.0)
        + float(data.get("mpi_compras", 0.0) or 0.0)
        - float(data.get("mpi_final", 0.0) or 0.0)
    )
    moi_total = totales_mo["MOI"]

    prorrateos_det: list[dict[str, Any]] = []
    otros_cif = 0.0
    gastos_adm_otros = 0.0
    gastos_vtas_otros = 0.0

    for g in data.get("gastos_compartidos", []):
        m = float(g.get("monto", 0.0) or 0.0)
        p_pr = float(g.get("pct_prod", 0.0) or 0.0)
        p_ad = float(g.get("pct_adm", 0.0) or 0.0)
        p_vt = float(g.get("pct_vtas", 0.0) or 0.0)
        m_pr = m * p_pr
        m_ad = m * p_ad
        m_vt = m * p_vt
        otros_cif += m_pr
        gastos_adm_otros += m_ad
        gastos_vtas_otros += m_vt
        prorrateos_det.append({
            "concepto": g.get("concepto", ""),
            "monto": m,
            "prod": m_pr,
            "adm": m_ad,
            "vtas": m_vt,
        })

    cif_real_total = mpi_consumo + moi_total + otros_cif
    g_adm_total = totales_mo["ADM"] + gastos_adm_otros
    g_vtas_total = totales_mo["VTAS"] + gastos_vtas_otros

    # 4. Estado de Costos de Producción y Costo de Ventas (Modo Integral)
    pep_ini = float(data.get("pep_inicial", 0.0) or 0.0)
    pep_fin = float(data.get("pep_final", 0.0) or 0.0)
    mod_total = totales_mo["MOD"]

    costo_incurrido = mpd_total + mod_total + cif_real_total
    costo_produccion_total = pep_ini + costo_incurrido - pep_fin
    cu_produccion = costo_produccion_total / uds_prod if uds_prod > 0 else 0.0

    inv_fin_pt_uds = max(uds_prod - uds_vend, 0.0)
    inv_fin_pt_val = inv_fin_pt_uds * cu_produccion
    costo_ventas = costo_produccion_total - inv_fin_pt_val

    ventas_tot = uds_vend * precio_vta
    utilidad_bruta = ventas_tot - costo_ventas
    utilidad_operativa = utilidad_bruta - g_adm_total - g_vtas_total

    # 5. Desglose por Órdenes de Producción (OT)
    base_cif = str(data.get("base_cif_pred", "MOD")).upper()
    tasa_pred = float(data.get("tasa_cif_predeterminada", 0.0) or 0.0)
    ordenes_raw = data.get("ordenes", [])

    # Prorratear costos "GENERAL" proporcionalmente si una OT no tiene asignación directa
    sum_ot_uds = sum(float(o.get("unidades", 0.0) or 0.0) for o in ordenes_raw)
    mpd_general = kardex["consumo_por_ot"].get("GENERAL", 0.0)
    mod_general = mod_por_ot.get("GENERAL", 0.0)

    ordenes_res: list[dict[str, Any]] = []
    tot_cif_aplicado = 0.0
    for o in ordenes_raw:
        cod = str(o.get("codigo", "OT"))
        u_ot = float(o.get("unidades", 0.0) or 0.0)
        peso = (u_ot / sum_ot_uds) if sum_ot_uds > 0 else 0.0

        mpd_ot = kardex["consumo_por_ot"].get(cod, 0.0) + mpd_general * peso
        # Si la suma directa por OT es 0 pero hay MPD total, distribuir proporcionalmente
        if mpd_ot == 0.0 and mpd_total > 0 and all(kardex["consumo_por_ot"].get(str(x.get("codigo")), 0.0) == 0.0 for x in ordenes_raw):
            mpd_ot = mpd_total * peso

        mod_ot = mod_por_ot.get(cod, 0.0) + mod_general * peso
        if mod_ot == 0.0 and mod_total > 0 and all(mod_por_ot.get(str(x.get("codigo")), 0.0) == 0.0 for x in ordenes_raw):
            mod_ot = mod_total * peso

        horas = float(o.get("horas_mod", 0.0) or 0.0)
        if base_cif == "HORAS":
            base_val = horas
        elif base_cif == "UNIDADES":
            base_val = u_ot
        elif base_cif == "PRIMO":
            base_val = mpd_ot + mod_ot
        else:  # MOD
            base_val = mod_ot

        cif_ap = base_val * tasa_pred
        tot_cif_aplicado += cif_ap
        costo_ot = mpd_ot + mod_ot + cif_ap
        cu_ot = costo_ot / u_ot if u_ot > 0 else 0.0
        pv_ot = float(o.get("precio_venta_u", precio_vta) or 0.0)
        estado_ot = str(o.get("estado", "TERMINADA_VENDIDA"))
        ingresos_ot = u_ot * pv_ot if "VENDIDA" in estado_ot else 0.0

        ordenes_res.append({
            "codigo": cod,
            "cliente": o.get("cliente", ""),
            "producto": o.get("producto", ""),
            "estado": estado_ot,
            "unidades": u_ot,
            "horas_mod": horas,
            "mpd": mpd_ot,
            "mod": mod_ot,
            "cif_aplicado": cif_ap,
            "costo_total": costo_ot,
            "costo_unitario": cu_ot,
            "precio_venta_u": pv_ot,
            "ingresos": ingresos_ot,
        })

    variacion_cif = cif_real_total - tot_cif_aplicado  # >0 subaplicado, <0 sobreaplicado

    return {
        "nombre": data.get("nombre", ""),
        "regimen": reg_code,
        "tasa_cargas": tasa_cargas,
        "kardex": kardex,
        "planilla": planilla_det,
        "totales_mo": totales_mo,
        "mpi_consumo": mpi_consumo,
        "otros_cif": otros_cif,
        "cif_real_total": cif_real_total,
        "gastos_adm_total": g_adm_total,
        "gastos_vtas_total": g_vtas_total,
        "prorrateos": prorrateos_det,
        "estado_costos": {
            "pep_inicial": pep_ini,
            "mpd": mpd_total,
            "mod": mod_total,
            "cif_real": cif_real_total,
            "costo_incurrido": costo_incurrido,
            "pep_final": pep_fin,
            "costo_produccion": costo_produccion_total,
            "unidades_producidas": uds_prod,
            "costo_unitario": cu_produccion,
            "unidades_vendidas": uds_vend,
            "inv_final_pt_uds": inv_fin_pt_uds,
            "inv_final_pt_val": inv_fin_pt_val,
            "costo_ventas": costo_ventas,
        },
        "pyg": {
            "ventas": ventas_tot,
            "costo_ventas": costo_ventas,
            "utilidad_bruta": utilidad_bruta,
            "gastos_adm": g_adm_total,
            "gastos_vtas": g_vtas_total,
            "utilidad_operativa": utilidad_operativa,
        },
        "ordenes": ordenes_res,
        "cif_aplicado_total": tot_cif_aplicado,
        "variacion_cif": variacion_cif,
        "tipo_variacion_cif": "Subaplicación (CIF Real > Aplicado)" if variacion_cif > 1e-6 else ("Sobreaplicación (CIF Aplicado > Real)" if variacion_cif < -1e-6 else "Exacto"),
    }


def export_ordenes_excel(res: dict[str, Any], out_path: Path) -> Path:
    wb = openpyxl.Workbook()
    hdr_fill = PatternFill("solid", fgColor="1E3A5F")
    hdr_font = Font(bold=True, color="FFFFFF")

    ws1 = wb.active
    ws1.title = "Kardex_MPD"
    ws1.append(["Fecha", "Tipo", "Detalle", "OT", "Ent. Cant", "Ent. CU", "Ent. Total", "Sal. Cant", "Sal. CU", "Sal. Total", "Saldo Cant", "Saldo CU", "Saldo Total"])
    for c in range(1, 14):
        ws1.cell(1, c).fill = hdr_fill
        ws1.cell(1, c).font = hdr_font
    for f in res["kardex"]["filas"]:
        ws1.append([
            f["fecha"], f["tipo"], f["detalle"], f["ot"],
            f["ent_qty"], round(f["ent_cu"], 4), round(f["ent_tot"], 2),
            f["sal_qty"], round(f["sal_cu"], 4), round(f["sal_tot"], 2),
            f["saldo_qty"], round(f["saldo_cu"], 4), round(f["saldo_tot"], 2),
        ])

    ws2 = wb.create_sheet("Mano_Obra_y_CIF")
    ws2.append(["Concepto", "Área", "OT", "Rem. Base", "Asig. Fam.", "Subtotal", "Cargas Soc.", "Total"])
    for r in res["planilla"]:
        ws2.append([r["concepto"], r["area"], r["ot"], round(r["rem_base"], 2), round(r["asig_fam"], 2), round(r["subtotal"], 2), round(r["cargas"], 2), round(r["total"], 2)])
    ws2.append([])
    ws2.append(["Prorrateo Gastos Compartidos", "Monto", "Producción", "Adm.", "Ventas"])
    for g in res["prorrateos"]:
        ws2.append([g["concepto"], round(g["monto"], 2), round(g["prod"], 2), round(g["adm"], 2), round(g["vtas"], 2)])

    ws3 = wb.create_sheet("Estado_Costos_y_OT")
    ec = res["estado_costos"]
    ws3.append(["ESTADO DE COSTOS DE PRODUCCIÓN Y VENTAS", "Valor"])
    for k, lbl in [
        ("pep_inicial", "(+) Inv. Inicial PEP"),
        ("mpd", "(+) MPD Consumida"),
        ("mod", "(+) MOD Total"),
        ("cif_real", "(+) CIF Real Total"),
        ("pep_final", "(-) Inv. Final PEP"),
        ("costo_produccion", "(=) Costo de Producción Total"),
        ("costo_unitario", "(=) Costo Unitario"),
        ("inv_final_pt_val", "(-) Inv. Final Productos Terminados"),
        ("costo_ventas", "(=) Costo de Ventas"),
    ]:
        ws3.append([lbl, round(ec[k], 4 if k == "costo_unitario" else 2)])

    ws3.append([])
    ws3.append(["ÓRDENES DE PRODUCCIÓN (OT)", "Cliente", "Producto", "Estado", "Uds", "MPD", "MOD", "CIF Aplicado", "Costo Total", "CU"])
    for o in res["ordenes"]:
        ws3.append([o["codigo"], o["cliente"], o["producto"], o["estado"], o["unidades"], round(o["mpd"], 2), round(o["mod"], 2), round(o["cif_aplicado"], 2), round(o["costo_total"], 2), round(o["costo_unitario"], 4)])

    for ws in wb.worksheets:
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 34)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path
