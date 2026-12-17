# -*- coding: utf-8 -*-
"""Motor 2: Prorrateo de Costos por Departamentos (Secciones Homogéneas).

Modela fielmente la metodología de reparto primario, subreparto en cascada de
centros auxiliares hacia principales, imputación de costes de aprovisionamiento a
materias primas, valoración de inventarios (MP y PT), coste de producción
(terminados y en curso) y cuenta de resultados funcional.

Incluye el caso precargado 'Bicicletas (Eléctricas y de Montaña)'.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

CENTROS_DEFAULT = [
    "Limpieza",
    "Calidad",
    "Aprovisionamiento",
    "Fabricación",
    "Distribución",
    "Administración general",
]

CENTROS_AUX_DEFAULT = ["Limpieza", "Calidad"]


def default_bicicletas_case() -> dict[str, Any]:
    """Retorna exactamente el caso 'Solución_bicicletas'."""
    return {
        "nombre": "Caso Bicicletas (Eléctricas y de Montaña)",
        "moneda": "$",
        "centros": list(CENTROS_DEFAULT),
        "auxiliares": list(CENTROS_AUX_DEFAULT),
        "costes_primarios": [
            {"concepto": "Personal", "Limpieza": 2_000_000.0, "Calidad": 2_000_000.0, "Aprovisionamiento": 4_000_000.0, "Fabricación": 2_000_000.0, "Distribución": 6_000_000.0, "Administración general": 4_000_000.0},
            {"concepto": "Prima de seguros", "Limpieza": 0.0, "Calidad": 0.0, "Aprovisionamiento": 0.0, "Fabricación": 4_500_000.0, "Distribución": 500_000.0, "Administración general": 0.0},
            {"concepto": "Arrendamientos", "Limpieza": 0.0, "Calidad": 500_000.0, "Aprovisionamiento": 2_000_000.0, "Fabricación": 5_000_000.0, "Distribución": 833_333.3333333334, "Administración general": 1_666_666.6666666667},
            {"concepto": "Suministros", "Limpieza": 1_500_000.0, "Calidad": 1_500_000.0, "Aprovisionamiento": 4_000_000.0, "Fabricación": 10_000_000.0, "Distribución": 1_500_000.0, "Administración general": 1_500_000.0},
            {"concepto": "Amortización de maquinaria", "Limpieza": 0.0, "Calidad": 0.0, "Aprovisionamiento": 0.0, "Fabricación": 4_000_000.0, "Distribución": 0.0, "Administración general": 0.0},
        ],
        # Unidades de reparto de cada centro auxiliar hacia los siguientes centros (subreparto en cascada)
        "drivers_auxiliares": {
            "Limpieza": {
                "unidad_obra": "Metros cuadrados",
                "reparto": {
                    "Calidad": 300.0,
                    "Aprovisionamiento": 1200.0,
                    "Fabricación": 3000.0,
                    "Distribución": 500.0,
                    "Administración general": 1000.0,
                },
            },
            "Calidad": {
                "unidad_obra": "Horas de calidad",
                "reparto": {
                    "Aprovisionamiento": 3000.0,
                    "Fabricación": 9000.0,
                    "Distribución": 0.0,
                    "Administración general": 0.0,
                },
            },
        },
        "materias_primas": [
            {
                "nombre": "Materias Primas A",
                "ei_uds": 0.0,
                "ei_cu": 0.0,
                "compras_uds": 2_500_000.0,
                "compras_cu": 12.0,
                "consumo_por_producto": {"Bicicletas eléctricas": 700_000.0, "Bicicletas de montaña": 1_400_000.0},
            },
            {
                "nombre": "Materias Primas B",
                "ei_uds": 10_000.0,
                "ei_cu": 22.0,
                "compras_uds": 425_000.0,
                "compras_cu": 25.0,
                "consumo_por_producto": {"Bicicletas eléctricas": 430_000.0, "Bicicletas de montaña": 0.0},
            },
        ],
        "productos": [
            {
                "nombre": "Bicicletas eléctricas",
                "uds_producidas": 55_000.0,
                "mod_total": 15_000_000.0,
                "ratio_fab": 0.60,  # 60% fabricación
                "ei_pt_uds": 300.0,
                "ei_pt_cu": 1020.0,
                "uds_vendidas": 52_000.0,
                "precio_venta": 1300.0,
                "wip_activo": False,
                "wip_uds": 0.0,
                "wip_pct_mp": 1.0,
                "wip_pct_mod": 0.6,
                "wip_pct_ggf": 0.6,
            },
            {
                "nombre": "Bicicletas de montaña",
                "uds_producidas": 72_000.0,
                "mod_total": 15_000_000.0,
                "ratio_fab": 0.40,  # 40% fabricación
                "ei_pt_uds": 0.0,
                "ei_pt_cu": 0.0,
                "uds_vendidas": 70_000.0,
                "precio_venta": 800.0,
                "wip_activo": True,
                "wip_uds": 8_000.0,
                "wip_pct_mp": 1.0,
                "wip_pct_mod": 0.6,
                "wip_pct_ggf": 0.6,
            },
        ],
        "metodo_pt": "PROMEDIO",  # PROMEDIO | PEPS
    }


def solve_departamentos(data: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta el modelo completo de Secciones Homogéneas / Departamentalización."""
    centros: list[str] = list(data.get("centros") or CENTROS_DEFAULT)
    auxiliares: list[str] = [a for a in (data.get("auxiliares") or CENTROS_AUX_DEFAULT) if a in centros]
    principales: list[str] = [c for c in centros if c not in auxiliares]

    # 1. Reparto primario
    primarios_tot: dict[str, float] = {c: 0.0 for c in centros}
    filas_primario: list[dict[str, Any]] = []
    for row in data.get("costes_primarios", []):
        rec = {"concepto": str(row.get("concepto", ""))}
        tot = 0.0
        for c in centros:
            val = float(row.get(c, 0.0) or 0.0)
            rec[c] = val
            primarios_tot[c] += val
            tot += val
        rec["Total"] = tot
        filas_primario.append(rec)

    total_costes_primarios = sum(primarios_tot.values())

    # 2. Subreparto en cascada de auxiliares a restantes centros
    saldo = dict(primarios_tot)
    subrepartos: list[dict[str, Any]] = []
    drivers_aux = data.get("drivers_auxiliares", {})
    for aux in auxiliares:
        a_repartir = saldo[aux]
        cfg = drivers_aux.get(aux, {})
        rep_map = cfg.get("reparto", {})
        tot_driver = sum(float(v or 0.0) for k, v in rep_map.items() if k != aux and k in centros)
        fila = {
            "concepto": f"Reparto {aux}",
            "unidad_obra": cfg.get("unidad_obra", "Base"),
            "total_driver": tot_driver,
        }
        for c in centros:
            if c == aux:
                fila[c] = -a_repartir
                saldo[c] -= a_repartir
            elif tot_driver > 0 and c in rep_map:
                peso = float(rep_map.get(c, 0.0) or 0.0) / tot_driver
                imp = a_repartir * peso
                fila[c] = imp
                saldo[c] += imp
            else:
                fila[c] = 0.0
        fila["Total"] = sum(fila[c] for c in centros)
        subrepartos.append(fila)

    totales_tras_subreparto = dict(saldo)
    coste_aprovisionamiento = totales_tras_subreparto.get("Aprovisionamiento", 0.0)
    coste_fabricacion = totales_tras_subreparto.get("Fabricación", 0.0)
    coste_distribucion = totales_tras_subreparto.get("Distribución", 0.0)
    coste_administracion = totales_tras_subreparto.get("Administración general", 0.0)

    # 3. Coste de Compras e Inventario de Materias Primas
    mps = data.get("materias_primas", [])
    total_valor_compra_directa = sum(
        float(m.get("compras_uds", 0.0) or 0.0) * float(m.get("compras_cu", 0.0) or 0.0) for m in mps
    )
    tasa_aprov = (
        coste_aprovisionamiento / total_valor_compra_directa if total_valor_compra_directa > 0 else 0.0
    )

    kardex_mp: list[dict[str, Any]] = []
    consumo_mp_por_prod: dict[str, dict[str, float]] = {}
    for mp in mps:
        nombre = str(mp.get("nombre", "MP"))
        ei_uds = float(mp.get("ei_uds", 0.0) or 0.0)
        ei_cu = float(mp.get("ei_cu", 0.0) or 0.0)
        ei_tot = ei_uds * ei_cu

        c_uds = float(mp.get("compras_uds", 0.0) or 0.0)
        c_cu_directo = float(mp.get("compras_cu", 0.0) or 0.0)
        c_directo = c_uds * c_cu_directo
        aprov_imp = c_directo * tasa_aprov
        c_total = c_directo + aprov_imp
        c_cu_con_aprov = c_total / c_uds if c_uds > 0 else 0.0

        uds_disp = ei_uds + c_uds
        val_disp = ei_tot + c_total
        cu_medio_salida = val_disp / uds_disp if uds_disp > 0 else 0.0

        cons_map = mp.get("consumo_por_producto", {})
        cons_uds = sum(float(v or 0.0) for v in cons_map.values())
        cons_tot = cons_uds * cu_medio_salida

        ef_uds = max(uds_disp - cons_uds, 0.0)
        ef_tot = max(val_disp - cons_tot, 0.0)

        for prod_name, u_p in cons_map.items():
            consumo_mp_por_prod.setdefault(prod_name, {})[nombre] = float(u_p or 0.0) * cu_medio_salida

        kardex_mp.append(
            {
                "nombre": nombre,
                "ei_uds": ei_uds,
                "ei_cu": ei_cu,
                "ei_tot": ei_tot,
                "compras_uds": c_uds,
                "compras_directo": c_directo,
                "aprovisionamiento": aprov_imp,
                "compras_total": c_total,
                "compras_cu": c_cu_con_aprov,
                "consumo_uds": cons_uds,
                "consumo_cu": cu_medio_salida,
                "consumo_tot": cons_tot,
                "ef_uds": ef_uds,
                "ef_cu": cu_medio_salida,
                "ef_tot": ef_tot,
            }
        )

    # 4. Coste de Producción + Inventario PT + Cuenta de Resultados
    prods = data.get("productos", [])
    sum_ratios_fab = sum(float(p.get("ratio_fab", 0.0) or 0.0) for p in prods)
    tot_uds_vendidas = sum(float(p.get("uds_vendidas", 0.0) or 0.0) for p in prods)
    metodo_pt = str(data.get("metodo_pt", "PROMEDIO")).upper()

    res_productos: list[dict[str, Any]] = []
    escenario_wip: list[dict[str, Any]] = []

    for p in prods:
        nombre = str(p.get("nombre", "Producto"))
        uds_prod = float(p.get("uds_producidas", 0.0) or 0.0)
        mp_detalle = consumo_mp_por_prod.get(nombre, {})
        mp_total = sum(mp_detalle.values())
        mod_total = float(p.get("mod_total", 0.0) or 0.0)

        ratio_fab = float(p.get("ratio_fab", 0.0) or 0.0)
        if sum_ratios_fab > 0:
            ggf_total = coste_fabricacion * (ratio_fab / sum_ratios_fab)
        else:
            ggf_total = 0.0

        coste_prod_total = mp_total + mod_total + ggf_total
        cu_prod = coste_prod_total / uds_prod if uds_prod > 0 else 0.0

        # Inventario Productos Terminados
        ei_pt_uds = float(p.get("ei_pt_uds", 0.0) or 0.0)
        ei_pt_cu = float(p.get("ei_pt_cu", 0.0) or 0.0)
        ei_pt_tot = ei_pt_uds * ei_pt_cu
        uds_vend = float(p.get("uds_vendidas", 0.0) or 0.0)

        if metodo_pt == "PEPS" and uds_vend <= ei_pt_uds:
            cpv_tot = uds_vend * ei_pt_cu
            cpv_cu = ei_pt_cu
        elif metodo_pt == "PEPS":
            rest = uds_vend - ei_pt_uds
            cpv_tot = ei_pt_tot + rest * cu_prod
            cpv_cu = cpv_tot / uds_vend if uds_vend > 0 else cu_prod
        else:
            disp_uds = ei_pt_uds + uds_prod
            disp_val = ei_pt_tot + coste_prod_total
            cu_pt_medio = disp_val / disp_uds if disp_uds > 0 else cu_prod
            cpv_cu = cu_pt_medio
            cpv_tot = uds_vend * cu_pt_medio

        ef_pt_uds = max(ei_pt_uds + uds_prod - uds_vend, 0.0)
        ef_pt_tot = max(ei_pt_tot + coste_prod_total - cpv_tot, 0.0)

        # Cuenta funcional
        precio_vta = float(p.get("precio_venta", 0.0) or 0.0)
        ventas = uds_vend * precio_vta
        margen_bruto = ventas - cpv_tot
        costes_comerciales = (
            coste_distribucion * (uds_vend / tot_uds_vendidas) if tot_uds_vendidas > 0 else 0.0
        )
        margen_comercial = margen_bruto - costes_comerciales

        res_productos.append(
            {
                "nombre": nombre,
                "uds_producidas": uds_prod,
                "mp_detalle": mp_detalle,
                "mp_total": mp_total,
                "mod_total": mod_total,
                "ggf_total": ggf_total,
                "coste_prod_total": coste_prod_total,
                "cu_prod": cu_prod,
                "ei_pt_uds": ei_pt_uds,
                "ei_pt_cu": ei_pt_cu,
                "ei_pt_tot": ei_pt_tot,
                "uds_vendidas": uds_vend,
                "cpv_cu": cpv_cu,
                "cpv_tot": cpv_tot,
                "ef_pt_uds": ef_pt_uds,
                "ef_pt_cu": cpv_cu,
                "ef_pt_tot": ef_pt_tot,
                "precio_venta": precio_vta,
                "ventas": ventas,
                "margen_bruto": margen_bruto,
                "costes_comerciales": costes_comerciales,
                "margen_comercial": margen_comercial,
            }
        )

        # Supuesto g) Unidades en curso (WIP)
        if p.get("wip_activo") and float(p.get("wip_uds", 0.0) or 0.0) > 0:
            w_uds = float(p.get("wip_uds", 0.0) or 0.0)
            pct_mp = float(p.get("wip_pct_mp", 1.0) or 0.0)
            pct_mod = float(p.get("wip_pct_mod", 0.6) or 0.0)
            pct_ggf = float(p.get("wip_pct_ggf", 0.6) or 0.0)

            ue_mp = uds_prod + w_uds * pct_mp
            ue_mod = uds_prod + w_uds * pct_mod
            ue_ggf = uds_prod + w_uds * pct_ggf

            cu_w_mp = mp_total / ue_mp if ue_mp > 0 else 0.0
            cu_w_mod = mod_total / ue_mod if ue_mod > 0 else 0.0
            cu_w_ggf = ggf_total / ue_ggf if ue_ggf > 0 else 0.0

            cu_term = cu_w_mp + cu_w_mod + cu_w_ggf
            cu_wip = cu_w_mp * pct_mp + cu_w_mod * pct_mod + cu_w_ggf * pct_ggf

            val_term = uds_prod * cu_term
            val_wip = w_uds * cu_wip
            escenario_wip.append(
                {
                    "producto": nombre,
                    "uds_terminadas": uds_prod,
                    "uds_wip": w_uds,
                    "pct_mp": pct_mp,
                    "pct_mod": pct_mod,
                    "pct_ggf": pct_ggf,
                    "ue_mp": ue_mp,
                    "ue_mod": ue_mod,
                    "ue_ggf": ue_ggf,
                    "cu_mp": cu_w_mp,
                    "cu_mod": cu_w_mod,
                    "cu_ggf": cu_w_ggf,
                    "cu_terminada": cu_term,
                    "cu_wip": cu_wip,
                    "val_terminadas": val_term,
                    "val_wip": val_wip,
                    "total_prod": val_term + val_wip,
                }
            )

    tot_ventas = sum(x["ventas"] for x in res_productos)
    tot_cpv = sum(x["cpv_tot"] for x in res_productos)
    tot_mb = tot_ventas - tot_cpv
    tot_comercial = sum(x["costes_comerciales"] for x in res_productos)
    tot_m_com = tot_mb - tot_comercial
    resultado_explotacion = tot_m_com - coste_administracion

    return {
        "centros": centros,
        "auxiliares": auxiliares,
        "principales": principales,
        "filas_primario": filas_primario,
        "primarios_tot": primarios_tot,
        "total_costes_primarios": total_costes_primarios,
        "subrepartos": subrepartos,
        "totales_tras_subreparto": totales_tras_subreparto,
        "coste_aprovisionamiento": coste_aprovisionamiento,
        "coste_fabricacion": coste_fabricacion,
        "coste_distribucion": coste_distribucion,
        "coste_administracion": coste_administracion,
        "tasa_aprovisionamiento": tasa_aprov,
        "kardex_mp": kardex_mp,
        "productos": res_productos,
        "escenario_wip": escenario_wip,
        "pyg": {
            "ventas": tot_ventas,
            "cpv": tot_cpv,
            "margen_bruto": tot_mb,
            "costes_comerciales": tot_comercial,
            "margen_comercial": tot_m_com,
            "costes_administracion": coste_administracion,
            "resultado_explotacion": resultado_explotacion,
        },
    }


def export_departamentos_excel(res: dict[str, Any], out_path: Path) -> Path:
    """Exporta reporte completo multi-hoja de Departamentalización."""
    wb = openpyxl.Workbook()
    hdr_fill = PatternFill("solid", fgColor="1E3A5F")
    hdr_font = Font(bold=True, color="FFFFFF")

    ws1 = wb.active
    ws1.title = "Reparto_Centros"
    centros = res["centros"]
    ws1.append(["Concepto"] + centros + ["Total"])
    for c_idx in range(1, len(centros) + 3):
        ws1.cell(1, c_idx).fill = hdr_fill
        ws1.cell(1, c_idx).font = hdr_font

    for fila in res["filas_primario"]:
        ws1.append([fila["concepto"]] + [round(fila[c], 2) for c in centros] + [round(fila["Total"], 2)])
    ws1.append(
        ["Total Costes Primarios"]
        + [round(res["primarios_tot"][c], 2) for c in centros]
        + [round(res["total_costes_primarios"], 2)]
    )
    ws1.append([])
    ws1.append(["Subreparto de Centros Auxiliares"] + [""] * (len(centros) + 1))
    for sub in res["subrepartos"]:
        ws1.append([sub["concepto"]] + [round(sub[c], 2) for c in centros] + [round(sub["Total"], 2)])
    ws1.append(
        ["Total tras Subreparto"]
        + [round(res["totales_tras_subreparto"][c], 2) for c in centros]
        + [round(sum(res["totales_tras_subreparto"].values()), 2)]
    )

    ws2 = wb.create_sheet("Compras_y_Kardex_MP")
    ws2.append(["Material", "EI Uds", "EI Total", "Compras Uds", "Compra Directa", "Aprov.", "Compra Total", "CU Compra", "Consumo Uds", "Consumo Total", "EF Uds", "EF Total"])
    for m in res["kardex_mp"]:
        ws2.append([
            m["nombre"], m["ei_uds"], round(m["ei_tot"], 2), m["compras_uds"], round(m["compras_directo"], 2),
            round(m["aprovisionamiento"], 2), round(m["compras_total"], 2), round(m["compras_cu"], 4),
            m["consumo_uds"], round(m["consumo_tot"], 2), m["ef_uds"], round(m["ef_tot"], 2),
        ])

    ws3 = wb.create_sheet("Produccion_y_PyG")
    ws3.append(["Producto", "Uds Prod.", "MP Total", "MOD", "GGF", "Coste Prod.", "CU Prod.", "Uds Vend.", "Ventas", "CPV", "Margen Bruto", "Costes Com.", "Margen Com."])
    for p in res["productos"]:
        ws3.append([
            p["nombre"], p["uds_producidas"], round(p["mp_total"], 2), round(p["mod_total"], 2),
            round(p["ggf_total"], 2), round(p["coste_prod_total"], 2), round(p["cu_prod"], 4),
            p["uds_vendidas"], round(p["ventas"], 2), round(p["cpv_tot"], 2),
            round(p["margen_bruto"], 2), round(p["costes_comerciales"], 2), round(p["margen_comercial"], 2),
        ])
    pyg = res["pyg"]
    ws3.append([])
    ws3.append(["RESULTADO DE EXPLOTACIÓN CONSOLIDADO", "", "", "", "", "", "", "", round(pyg["ventas"], 2), round(pyg["cpv"], 2), round(pyg["margen_bruto"], 2), round(pyg["costes_comerciales"], 2), round(pyg["resultado_explotacion"], 2)])

    if res["escenario_wip"]:
        ws4 = wb.create_sheet("Escenario_WIP")
        ws4.append(["Producto", "Uds Term.", "Uds en Curso", "UE MP", "UE MOD", "UE GGF", "CU Term.", "CU En Curso", "Valor Term.", "Valor En Curso", "Total"])
        for w in res["escenario_wip"]:
            ws4.append([
                w["producto"], w["uds_terminadas"], w["uds_wip"], w["ue_mp"], w["ue_mod"], w["ue_ggf"],
                round(w["cu_terminada"], 4), round(w["cu_wip"], 4), round(w["val_terminadas"], 2),
                round(w["val_wip"], 2), round(w["total_prod"], 2),
            ])

    for ws in wb.worksheets:
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 28)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path
