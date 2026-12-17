# -*- coding: utf-8 -*-
"""Motor 3: Costeo por Procesos Multidepartamento.

Soporta los 3 métodos de las plantillas:
1) SIN_II   — Escenario sin inventario inicial (Maquinado -> Pulido)
2) PROMEDIO — Promedio Ponderado con inventario inicial (p2 Hilado -> Tejido)
3) PEPS     — Método PEPS / FIFO con separación del costo para terminar II (p1 Hilado -> Tejido)

Maneja N departamentos secuenciales transfiriendo el costo acumulado del
departamento anterior, y evita errores de división por cero.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill


def preset_sin_ii() -> dict[str, Any]:
    return {
        "nombre": "Escenario Sin Inventario Inicial (Maquinado -> Pulido)",
        "metodo": "SIN_II",
        "moneda": "$",
        "departamentos": [
            {
                "nombre": "MAQUINADO",
                "u_ii": 0.0,
                "u_comenzadas": 40_000.0,
                "u_transferidas": 30_000.0,
                "u_if": 10_000.0,
                "pct_if_mpd": 1.0,
                "pct_if_mod": 0.8,
                "pct_if_cif": 0.8,
                "pct_ii_mpd": 0.0,
                "pct_ii_mod": 0.0,
                "pct_ii_cif": 0.0,
                "c_per_mpd": 300_000.0,
                "c_per_mod": 212_800.0,
                "c_per_cif": 104_500.0,
                "c_ii_mpd": 0.0,
                "c_ii_mod": 0.0,
                "c_ii_cif": 0.0,
                "c_ii_dpto_ant": 0.0,
            },
            {
                "nombre": "PULIDO",
                "u_ii": 0.0,
                "u_comenzadas": 30_000.0,
                "u_transferidas": 25_000.0,
                "u_if": 5_000.0,
                "pct_if_mpd": 0.0,
                "pct_if_mod": 0.5,
                "pct_if_cif": 0.5,
                "pct_ii_mpd": 0.0,
                "pct_ii_mod": 0.0,
                "pct_ii_cif": 0.0,
                "c_per_mpd": 0.0,
                "c_per_mod": 259_875.0,
                "c_per_cif": 222_750.0,
                "c_ii_mpd": 0.0,
                "c_ii_mod": 0.0,
                "c_ii_cif": 0.0,
                "c_ii_dpto_ant": 0.0,
            },
        ],
    }


def preset_promedio_p2() -> dict[str, Any]:
    return {
        "nombre": "Con Inventario Inicial — Promedio Ponderado (p2 Hilado -> Tejido)",
        "metodo": "PROMEDIO",
        "moneda": "$",
        "departamentos": [
            {
                "nombre": "HILADO",
                "u_ii": 5_000.0,
                "u_comenzadas": 25_000.0,
                "u_transferidas": 28_000.0,
                "u_if": 2_000.0,
                "pct_if_mpd": 1.0,
                "pct_if_mod": 0.8,
                "pct_if_cif": 0.8,
                "pct_ii_mpd": 1.0,
                "pct_ii_mod": 0.4,
                "pct_ii_cif": 0.4,
                "c_per_mpd": 693_600.0,
                "c_per_mod": 1_142_640.0,
                "c_per_cif": 0.0,
                "c_ii_mpd": 120_000.0,
                "c_ii_mod": 82_800.0,
                "c_ii_cif": 0.0,
                "c_ii_dpto_ant": 0.0,
            },
            {
                "nombre": "TEJIDO",
                "u_ii": 8_000.0,
                "u_comenzadas": 28_000.0,
                "u_transferidas": 33_000.0,
                "u_if": 3_000.0,
                "pct_if_mpd": 1.0,
                "pct_if_mod": 0.5,
                "pct_if_cif": 0.5,
                "pct_ii_mpd": 1.0,
                "pct_ii_mod": 0.5,
                "pct_ii_cif": 0.5,
                "c_per_mpd": 455_400.0,
                "c_per_mod": 1_537_200.0,
                "c_per_cif": 0.0,
                "c_ii_mpd": 0.0,
                "c_ii_mod": 201_600.0,
                "c_ii_cif": 0.0,
                "c_ii_dpto_ant": 543_840.0,
            },
        ],
    }


def preset_peps_p1() -> dict[str, Any]:
    return {
        "nombre": "Con Inventario Inicial — Método PEPS / FIFO (Hilado -> Tejido)",
        "metodo": "PEPS",
        "moneda": "$",
        "departamentos": [
            {
                "nombre": "HILADO",
                "u_ii": 3_000.0,
                "u_comenzadas": 12_000.0,
                "u_transferidas": 10_000.0,
                "u_if": 5_000.0,
                "pct_if_mpd": 1.0,
                "pct_if_mod": 0.6,
                "pct_if_cif": 0.6,
                "pct_ii_mpd": 1.0,
                "pct_ii_mod": 0.6,
                "pct_ii_cif": 0.6,
                "c_per_mpd": 960_000.0,
                "c_per_mod": 224_000.0,
                "c_per_cif": 1_120_000.0,
                "c_ii_mpd": 240_000.0,
                "c_ii_mod": 36_000.0,
                "c_ii_cif": 180_000.0,
                "c_ii_dpto_ant": 0.0,
            },
            {
                "nombre": "TEJIDO",
                "u_ii": 4_000.0,
                "u_comenzadas": 10_000.0,
                "u_transferidas": 9_000.0,
                "u_if": 5_000.0,
                "pct_if_mpd": 0.0,
                "pct_if_mod": 0.4,
                "pct_if_cif": 0.4,
                "pct_ii_mpd": 1.0,
                "pct_ii_mod": 0.5,
                "pct_ii_cif": 0.5,
                "c_per_mpd": 104_000.0,
                "c_per_mod": 920_000.0,
                "c_per_cif": 370_000.0,
                "c_ii_mpd": 76_000.0,
                "c_ii_mod": 180_000.0,
                "c_ii_cif": 70_000.0,
                "c_ii_dpto_ant": 800_000.0,
            },
        ],
    }


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 1e-12 else 0.0


def solve_procesos(data: dict[str, Any]) -> dict[str, Any]:
    """Resuelve costeo secuencial multidepartamento bajo SIN_II, PROMEDIO o PEPS."""
    metodo = str(data.get("metodo", "PROMEDIO")).upper()
    depts_in = data.get("departamentos", [])
    resultados_dptos: list[dict[str, Any]] = []

    costo_transferido_prev = 0.0
    cu_acumulado_prev = 0.0

    for idx, d in enumerate(depts_in):
        nombre = str(d.get("nombre", f"Depto {idx + 1}"))
        u_ii = 0.0 if metodo == "SIN_II" else float(d.get("u_ii", 0.0) or 0.0)
        u_recib_o_comenz = costo_transferido_prev_u = float(d.get("u_comenzadas", 0.0) or 0.0)
        u_para_costear = u_ii + u_recib_o_comenz

        u_transf = float(d.get("u_transferidas", 0.0) or 0.0)
        u_if = float(d.get("u_if", 0.0) or 0.0)
        u_costeadas = u_transf + u_if
        cuadre_unidades_ok = abs(u_para_costear - u_costeadas) < 1e-6

        pct_if = {
            "mpd": float(d.get("pct_if_mpd", 1.0) or 0.0),
            "mod": float(d.get("pct_if_mod", 0.0) or 0.0),
            "cif": float(d.get("pct_if_cif", 0.0) or 0.0),
        }
        pct_ii = {
            "mpd": float(d.get("pct_ii_mpd", 1.0) or 0.0),
            "mod": float(d.get("pct_ii_mod", 0.0) or 0.0),
            "cif": float(d.get("pct_ii_cif", 0.0) or 0.0),
        }

        c_per = {
            "mpd": float(d.get("c_per_mpd", 0.0) or 0.0),
            "mod": float(d.get("c_per_mod", 0.0) or 0.0),
            "cif": float(d.get("c_per_cif", 0.0) or 0.0),
        }
        c_per_tot = sum(c_per.values())

        c_ii = {
            "mpd": 0.0 if metodo == "SIN_II" else float(d.get("c_ii_mpd", 0.0) or 0.0),
            "mod": 0.0 if metodo == "SIN_II" else float(d.get("c_ii_mod", 0.0) or 0.0),
            "cif": 0.0 if metodo == "SIN_II" else float(d.get("c_ii_cif", 0.0) or 0.0),
        }
        c_ii_ant = 0.0 if (metodo == "SIN_II" or idx == 0) else float(d.get("c_ii_dpto_ant", 0.0) or 0.0)
        c_ii_propio = sum(c_ii.values())
        c_ii_tot = c_ii_propio + c_ii_ant

        ue_if_part = {k: u_if * pct_if[k] for k in ("mpd", "mod", "cif")}
        ue_ii_part = {k: u_ii * pct_ii[k] for k in ("mpd", "mod", "cif")}

        if metodo in ("SIN_II", "PROMEDIO"):
            ue = {k: u_transf + ue_if_part[k] for k in ("mpd", "mod", "cif")}
            cue = {k: _safe_div(c_per[k] + c_ii[k], ue[k]) for k in ("mpd", "mod", "cif")}
            cue_propio = sum(cue.values())

            # Costo departamento anterior ponderado con el saldo inicial del depto anterior
            if idx == 0:
                cue_dpto_ant = 0.0
            else:
                den_ant = u_para_costear
                cue_dpto_ant = _safe_div(c_ii_ant + costo_transferido_prev, den_ant)

            cue_acumulado = cue_propio + cue_dpto_ant
            val_transf_propio = u_transf * cue_propio
            val_transf_acum = u_transf * cue_acumulado

            val_if_propio = {k: cue[k] * ue_if_part[k] for k in ("mpd", "mod", "cif")}
            val_if_dpto_ant = u_if * cue_dpto_ant if idx > 0 else 0.0
            val_if_tot_acum = sum(val_if_propio.values()) + val_if_dpto_ant

            costo_total_depto_propio = c_ii_propio + c_per_tot
            costo_total_depto_acum = c_ii_tot + c_per_tot + costo_transferido_prev

            # Detalle para Depto 2 igual que p2
            costo_ii_terminar = 0.0
            costo_transf_nuevas = val_transf_acum
            cu_prev_siguiente = cu_acumulado_prev + cue_propio if idx > 0 else cue_propio

        else:  # PEPS / FIFO
            ue = {k: u_transf + ue_if_part[k] - ue_ii_part[k] for k in ("mpd", "mod", "cif")}
            cue = {k: _safe_div(c_per[k], ue[k]) for k in ("mpd", "mod", "cif")}
            cue_propio = sum(cue.values())

            # Costo adicional para terminar inventario inicial
            c_terminar_ii_det = {k: cue[k] * (1.0 - pct_ii[k]) * u_ii for k in ("mpd", "mod", "cif")}
            costo_ii_terminar = sum(c_terminar_ii_det.values())
            costo_ii_terminado_tot = costo_ii_terminar + c_ii_tot

            # Unidades iniciadas y terminadas en el periodo
            u_nuevas_transf = max(u_transf - u_ii, 0.0)
            cue_dpto_ant = _safe_div(costo_transferido_prev, u_recib_o_comenz) if idx > 0 else 0.0
            cue_acumulado = cue_propio + cue_dpto_ant
            costo_transf_nuevas = u_nuevas_transf * cue_acumulado
            val_transf_acum = costo_ii_terminado_tot + costo_transf_nuevas
            val_transf_propio = val_transf_acum - (costo_transferido_prev if idx > 0 else 0.0)

            val_if_propio = {k: cue[k] * ue_if_part[k] for k in ("mpd", "mod", "cif")}
            val_if_dpto_ant = u_if * cue_dpto_ant if idx > 0 else 0.0
            val_if_tot_acum = sum(val_if_propio.values()) + val_if_dpto_ant

            costo_total_depto_propio = c_ii_propio + c_per_tot
            costo_total_depto_acum = c_ii_tot + c_per_tot + costo_transferido_prev

        costo_transferido_prev = val_transf_acum
        cu_acumulado_prev = cue_acumulado

        resultados_dptos.append(
            {
                "nombre": nombre,
                "u_ii": u_ii,
                "u_comenzadas": u_recib_o_comenz,
                "u_para_costear": u_para_costear,
                "u_transferidas": u_transf,
                "u_if": u_if,
                "u_costeadas": u_costeadas,
                "cuadre_unidades_ok": cuadre_unidades_ok,
                "pct_if": pct_if,
                "pct_ii": pct_ii,
                "ue_if_part": ue_if_part,
                "ue_ii_part": ue_ii_part,
                "ue": ue,
                "c_per": c_per,
                "c_per_tot": c_per_tot,
                "c_ii": c_ii,
                "c_ii_ant": c_ii_ant,
                "c_ii_tot": c_ii_tot,
                "cue": cue,
                "cue_propio": cue_propio,
                "cue_dpto_ant": cue_dpto_ant,
                "cue_acumulado": cue_acumulado,
                "costo_ii_terminar": costo_ii_terminar,
                "costo_transf_nuevas": costo_transf_nuevas,
                "val_transferidas_acum": val_transf_acum,
                "val_if_propio": val_if_propio,
                "val_if_dpto_ant": val_if_dpto_ant,
                "val_if_tot_acum": val_if_tot_acum,
                "costo_total_disponible": costo_total_depto_acum,
                "costo_total_asignado": val_transf_acum + val_if_tot_acum,
            }
        )

    ultimo = resultados_dptos[-1] if resultados_dptos else None
    return {
        "nombre": data.get("nombre", "Proceso"),
        "metodo": metodo,
        "departamentos": resultados_dptos,
        "resumen_final": {
            "unidades_terminadas": ultimo["u_transferidas"] if ultimo else 0.0,
            "costo_unitario_final": ultimo["cue_acumulado"] if ultimo else 0.0,
            "costo_total_terminadas": ultimo["val_transferidas_acum"] if ultimo else 0.0,
            "costo_inventario_final_ultimo": ultimo["val_if_tot_acum"] if ultimo else 0.0,
        },
    }


def export_procesos_excel(res: dict[str, Any], out_path: Path) -> Path:
    """Exporta reporte completo de Costeo por Procesos a Excel."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Costeo_Por_Procesos"

    hdr_fill = PatternFill("solid", fgColor="1E3A5F")
    hdr_font = Font(bold=True, color="FFFFFF")

    dptos = res["departamentos"]
    names = [d["nombre"] for d in dptos]
    ws.append([f"MÉTODO: {res['metodo']} — {res.get('nombre', '')}"])
    ws.append(["Concepto"] + names)
    for col_idx in range(1, len(names) + 2):
        ws.cell(2, col_idx).fill = hdr_fill
        ws.cell(2, col_idx).font = hdr_font

    rows_spec = [
        ("1. FLUJO FÍSICO", None),
        ("Inventario inicial (u)", lambda d: d["u_ii"]),
        ("Unidades comenzadas / recibidas (u)", lambda d: d["u_comenzadas"]),
        ("Total para costear (u)", lambda d: d["u_para_costear"]),
        ("Unidades terminadas y transferidas (u)", lambda d: d["u_transferidas"]),
        ("Inventario final en proceso (u)", lambda d: d["u_if"]),
        ("2. UNIDADES EQUIVALENTES", None),
        ("UE Materia Prima Directa", lambda d: round(d["ue"]["mpd"], 2)),
        ("UE Mano de Obra Directa", lambda d: round(d["ue"]["mod"], 2)),
        ("UE Costos Indirectos (CIF)", lambda d: round(d["ue"]["cif"], 2)),
        ("3. COSTO UNITARIO EQUIVALENTE", None),
        ("CUE MPD", lambda d: round(d["cue"]["mpd"], 4)),
        ("CUE MOD", lambda d: round(d["cue"]["mod"], 4)),
        ("CUE CIF", lambda d: round(d["cue"]["cif"], 4)),
        ("CUE Propio Departamento", lambda d: round(d["cue_propio"], 4)),
        ("CUE Depto Anterior", lambda d: round(d["cue_dpto_ant"], 4)),
        ("CUE Acumulado Total", lambda d: round(d["cue_acumulado"], 4)),
        ("4. ASIGNACIÓN DE COSTOS", None),
        ("Costo Total Transferido Acumulado", lambda d: round(d["val_transferidas_acum"], 2)),
        ("Costo IF - MPD", lambda d: round(d["val_if_propio"]["mpd"], 2)),
        ("Costo IF - MOD", lambda d: round(d["val_if_propio"]["mod"], 2)),
        ("Costo IF - CIF", lambda d: round(d["val_if_propio"]["cif"], 2)),
        ("Costo IF - Depto Anterior", lambda d: round(d["val_if_dpto_ant"], 2)),
        ("Total Inventario Final en Proceso", lambda d: round(d["val_if_tot_acum"], 2)),
        ("Total Costos Asignados", lambda d: round(d["costo_total_asignado"], 2)),
    ]

    for label, fn in rows_spec:
        if fn is None:
            ws.append([label] + [""] * len(dptos))
        else:
            ws.append([label] + [fn(d) for d in dptos])

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 14), 38)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path
