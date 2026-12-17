# -*- coding: utf-8 -*-
"""Motor 5: Costos Estándar, Análisis de Variaciones y Contabilización PUC.

Basado en la Guía de Estudio 'COSTOS ESTANDAR' (UNAB — Contaduría Pública):
- Hoja de especificaciones estándar (MPD, MOD con holgura, CIF Teórica/Media y TStF+TStV).
- Comparador de compra de materiales: Método del Kardex al Estándar vs. Kardex al Real
  con asientos PUC automáticos (1405, 2205, 7105).
- Análisis completo de variaciones:
  * MPD: Variación de Precio + Variación de Cantidad
  * MOD: Variación de Salario/Tarifa + Variación de Tiempo/Eficiencia
  * CIF (3 variaciones): Presupuesto + Capacidad/Volumen + Eficiencia
- Diagnóstico automático de causas según la guía.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill

CAUSAS_GUIA: dict[str, list[str]] = {
    "MPD_PRECIO": [
        "Fluctuaciones de precios en el mercado.",
        "Compras en lugares inadecuados que generan mayores costos de transporte.",
        "Pagos adicionales para obtener mayor rapidez en el transporte.",
        "Compra de materiales en lotes muy pequeños.",
        "Falta de liquidez para aprovechar descuentos comerciales de proveedores.",
        "Inexperiencia al comprar a proveedores con precios más altos.",
    ],
    "MPD_CANTIDAD": [
        "Desperdicios por utilización inadecuada o desperfectos de las máquinas.",
        "Mal manejo y descuido de los materiales por parte de los operarios.",
        "Uso de materiales fuera de las especificaciones técnicas estándar.",
    ],
    "MOD_SALARIO": [
        "Cambios imprevistos en tasas salariales, decretos mínimos o acuerdos sindicales.",
        "Reclasificación no prevista de puestos o categorías salariales.",
        "Asignación de personal de mayor tarifa a operaciones de menor nivel.",
    ],
    "MOD_EFICIENCIA": [
        "Cambio brusco de métodos o pérdida de ritmo y rendimiento laboral.",
        "Desmejoramiento de condiciones ambientales o ergonomía en planta.",
        "Paradas por material defectuoso o fallas mecánicas no contempladas en la holgura.",
    ],
    "CIF_PRESUPUESTO": [
        "Desviación entre CIF reales incurridos y el presupuesto flexible para el nivel ejecutado.",
        "Variación en precios de energía, suministros, mantenimiento o arrendamientos.",
    ],
    "CIF_CAPACIDAD": [
        "Diferencia entre el Nivel de Operación Presupuestado (NOP) y la capacidad realmente utilizada.",
        "Subutilización de planta por falta de pedidos, paros o cuellos de botella.",
    ],
    "CIF_EFICIENCIA": [
        "Uso ineficiente o eficiente de las horas base (MOD/máquina) frente al estándar permitido.",
    ],
}


def default_compania_x_case() -> dict[str, Any]:
    """Caso precargado de la Guía UNAB: Compañía X — Fabricación de Sillas Metálicas."""
    return {
        "nombre": "Compañía X — Sillas Metálicas (Guía UNAB)",
        "producto": "Silla Metálica Estándar",
        "moneda": "$",
        "unidades_producidas": 100.0,
        # Hoja de especificaciones estándar por unidad (pág. 5) y compras enero (pág. 6)
        "materiales": [
            {
                "codigo": "X",
                "nombre": "Material X (libras)",
                "unidad": "libra",
                "q_std_unit": 10.0,
                "p_std": 200.0,
                "q_comprada": 1_000.0,
                "p_real_compra": 200.0,
                "q_usada": 1_020.0,
            },
            {
                "codigo": "Y",
                "nombre": "Material Y (metros)",
                "unidad": "metro",
                "q_std_unit": 3.0,
                "p_std": 300.0,
                "q_comprada": 500.0,
                "p_real_compra": 310.0,
                "q_usada": 310.0,
            },
            {
                "codigo": "Z",
                "nombre": "Material Z (metros)",
                "unidad": "metro",
                "q_std_unit": 5.0,
                "p_std": 100.0,
                "q_comprada": 300.0,
                "p_real_compra": 90.0,
                "q_usada": 495.0,
            },
        ],
        # MOD: 2 operaciones por silla según guía pág. 5
        "operaciones_mod": [
            {
                "operacion": "Op. 1 — Corte y Doblado",
                "h_base_unit": 1.25,
                "holgura_pct": 0.12,  # +12% suplemento por actividades no productivas
                "tarifa_std": 8_500.0,
                "h_reales_totales": 145.0,
                "tarifa_real": 8_700.0,
            },
            {
                "operacion": "Op. 2 — Soldadura y Pintura",
                "h_base_unit": 1.50,
                "holgura_pct": 0.10,
                "tarifa_std": 9_200.0,
                "h_reales_totales": 160.0,
                "tarifa_real": 9_100.0,
            },
        ],
        # CIF según fórmulas pág. 9: TStF = CIFPF/NOP, TStV = CIFPV/NOP, TSt = TStF + TStV
        "capacidad_tipo": "MEDIA",  # TEORICA | MEDIA
        "base_nop_nombre": "Horas MOD",
        "nop": 320.0,
        "cif_p_fijo": 960_000.0,
        "cif_p_variable": 640_000.0,
        "cif_real_total": 1_585_000.0,
    }


def _clasificar_var(valor: float) -> str:
    """Convención de costos estándar: >0 Desfavorable (Real > Estándar), <0 Favorable."""
    if valor > 1e-6:
        return "Desfavorable"
    if valor < -1e-6:
        return "Favorable"
    return "Sin variación"


def solve_estandar_puc(data: dict[str, Any]) -> dict[str, Any]:
    """Calcula especificaciones, Kardex al Estándar vs Real, variaciones MPD/MOD/CIF y asientos PUC."""
    uds = float(data.get("unidades_producidas", 1.0) or 1.0)

    # 1. MPD: Especificación, Compra (2 métodos PUC) y Consumo (Variación de Cantidad)
    mats_res: list[dict[str, Any]] = []
    asientos_estandar: list[dict[str, Any]] = []
    tot_compra_real = 0.0
    tot_compra_estandar = 0.0
    tot_var_precio_compra = 0.0
    tot_var_cantidad_mp = 0.0
    tot_mp_std_unit = 0.0

    for m in data.get("materiales", []):
        cod = str(m.get("codigo", ""))
        nombre = str(m.get("nombre", cod))
        q_std_u = float(m.get("q_std_unit", 0.0) or 0.0)
        p_std = float(m.get("p_std", 0.0) or 0.0)
        q_comp = float(m.get("q_comprada", 0.0) or 0.0)
        p_real = float(m.get("p_real_compra", 0.0) or 0.0)
        q_usada = float(m.get("q_usada", 0.0) or 0.0)

        costo_unit_std = q_std_u * p_std
        tot_mp_std_unit += costo_unit_std

        inv_std_compra = q_comp * p_std
        prov_real_compra = q_comp * p_real
        var_precio_compra = prov_real_compra - inv_std_compra  # >0 Desfavorable, <0 Favorable

        q_std_permitida = uds * q_std_u
        var_cantidad = (q_usada - q_std_permitida) * p_std

        tot_compra_real += prov_real_compra
        tot_compra_estandar += inv_std_compra
        tot_var_precio_compra += var_precio_compra
        tot_var_cantidad_mp += var_cantidad

        mats_res.append({
            "codigo": cod,
            "nombre": nombre,
            "unidad": m.get("unidad", "u"),
            "q_std_unit": q_std_u,
            "p_std": p_std,
            "costo_std_por_producto": costo_unit_std,
            "q_comprada": q_comp,
            "p_real_compra": p_real,
            "inv_std_compra": inv_std_compra,
            "prov_real_compra": prov_real_compra,
            "var_precio_compra": var_precio_compra,
            "estado_var_precio": _clasificar_var(var_precio_compra),
            "q_std_permitida": q_std_permitida,
            "q_usada": q_usada,
            "var_cantidad": var_cantidad,
            "estado_var_cantidad": _clasificar_var(var_cantidad),
        })

        # Asientos PUC bajo Método 1: Kardex al Estándar
        asientos_estandar.append({
            "material": f"{cod} — {nombre}",
            "cuenta": "1405 Inventario de materiales",
            "debito": inv_std_compra,
            "credito": 0.0,
            "detalle": f"{q_comp:,.0f} x {p_std:,.2f} (Estándar)",
        })
        if var_precio_compra > 1e-6:
            asientos_estandar.append({
                "material": f"{cod} — {nombre}",
                "cuenta": "7105 Variación desfavorable de materiales",
                "debito": var_precio_compra,
                "credito": 0.0,
                "detalle": f"Sobreprecio compra ({p_real:,.2f} vs {p_std:,.2f})",
            })
        elif var_precio_compra < -1e-6:
            asientos_estandar.append({
                "material": f"{cod} — {nombre}",
                "cuenta": "7105 Variación favorable de materiales",
                "debito": 0.0,
                "credito": abs(var_precio_compra),
                "detalle": f"Ahorro en compra ({p_real:,.2f} vs {p_std:,.2f})",
            })
        asientos_estandar.append({
            "material": f"{cod} — {nombre}",
            "cuenta": "2205 Proveedores",
            "debito": 0.0,
            "credito": prov_real_compra,
            "detalle": f"{q_comp:,.0f} x {p_real:,.2f} (Real)",
        })

    asientos_real = [
        {
            "material": "Compra consolidada (Todos los materiales)",
            "cuenta": "1405 Inventario de materiales",
            "debito": tot_compra_real,
            "credito": 0.0,
            "detalle": "Registro al costo real de factura",
        },
        {
            "material": "Compra consolidada (Todos los materiales)",
            "cuenta": "2205 Proveedores",
            "debito": 0.0,
            "credito": tot_compra_real,
            "detalle": "Obligación total a valor real",
        },
    ]

    # 2. MOD: Estándar con holgura y Variaciones Salario + Eficiencia
    ops_res: list[dict[str, Any]] = []
    tot_mod_std_unit = 0.0
    tot_hs_std_permitidas = 0.0
    tot_hr_mod = 0.0
    tot_mod_real = 0.0
    tot_mod_std_aplicada = 0.0
    tot_var_salario = 0.0
    tot_var_eficiencia_mod = 0.0

    for op in data.get("operaciones_mod", []):
        h_base = float(op.get("h_base_unit", 0.0) or 0.0)
        holgura = float(op.get("holgura_pct", 0.0) or 0.0)
        h_std_unit = h_base * (1.0 + holgura)
        t_std = float(op.get("tarifa_std", 0.0) or 0.0)
        c_std_u = h_std_unit * t_std
        tot_mod_std_unit += c_std_u

        hs_perm = uds * h_std_unit
        h_real = float(op.get("h_reales_totales", 0.0) or 0.0)
        t_real = float(op.get("tarifa_real", 0.0) or 0.0)

        mod_real = h_real * t_real
        mod_std_ap = hs_perm * t_std
        var_sal = (t_real - t_std) * h_real
        var_efi = (h_real - hs_perm) * t_std

        tot_hs_std_permitidas += hs_perm
        tot_hr_mod += h_real
        tot_mod_real += mod_real
        tot_mod_std_aplicada += mod_std_ap
        tot_var_salario += var_sal
        tot_var_eficiencia_mod += var_efi

        ops_res.append({
            "operacion": op.get("operacion", "Operación"),
            "h_base_unit": h_base,
            "holgura_pct": holgura,
            "h_std_unit": h_std_unit,
            "tarifa_std": t_std,
            "costo_std_por_producto": c_std_u,
            "hs_permitidas": hs_perm,
            "h_reales": h_real,
            "tarifa_real": t_real,
            "mod_real": mod_real,
            "mod_std_aplicada": mod_std_ap,
            "var_salario": var_sal,
            "estado_var_sal": _clasificar_var(var_sal),
            "var_eficiencia": var_efi,
            "estado_var_efi": _clasificar_var(var_efi),
        })

    # 3. CIF: Tasas Estándar (Fija, Variable, Total) y 3 Variaciones (Presupuesto, Capacidad, Eficiencia)
    nop = float(data.get("nop", 0.0) or 0.0)
    cifpf = float(data.get("cif_p_fijo", 0.0) or 0.0)
    cifpv = float(data.get("cif_p_variable", 0.0) or 0.0)
    cifp = cifpf + cifpv
    cif_real = float(data.get("cif_real_total", 0.0) or 0.0)

    tst_f = cifpf / nop if nop > 0 else 0.0
    tst_v = cifpv / nop if nop > 0 else 0.0
    tst = tst_f + tst_v

    hs_std_tot_unit = sum(x["h_std_unit"] for x in ops_res)
    cif_std_unit = hs_std_tot_unit * tst
    cif_aplicado_std = tot_hs_std_permitidas * tst

    # Presupuesto flexible a horas reales: CIFPF + TStV * Hr
    presup_flexible_hr = cifpf + tst_v * tot_hr_mod
    var_cif_presupuesto = cif_real - presup_flexible_hr
    var_cif_capacidad = (nop - tot_hr_mod) * tst_f
    var_cif_eficiencia = (tot_hr_mod - tot_hs_std_permitidas) * tst
    var_cif_neta = cif_real - cif_aplicado_std

    # 4. Tarjeta de Costo Estándar Unitario y Diagnóstico de Causas
    costo_estandar_unit = tot_mp_std_unit + tot_mod_std_unit + cif_std_unit

    alertas_causas: list[dict[str, Any]] = []
    checks = [
        ("MPD — Variación de Precio (Compra)", tot_var_precio_compra, "MPD_PRECIO"),
        ("MPD — Variación de Cantidad (Consumo)", tot_var_cantidad_mp, "MPD_CANTIDAD"),
        ("MOD — Variación de Salario / Tarifa", tot_var_salario, "MOD_SALARIO"),
        ("MOD — Variación de Tiempo / Eficiencia", tot_var_eficiencia_mod, "MOD_EFICIENCIA"),
        ("CIF — Variación de Presupuesto", var_cif_presupuesto, "CIF_PRESUPUESTO"),
        ("CIF — Variación de Capacidad / Volumen", var_cif_capacidad, "CIF_CAPACIDAD"),
        ("CIF — Variación de Eficiencia", var_cif_eficiencia, "CIF_EFICIENCIA"),
    ]
    for titulo, monto, key in checks:
        estado = _clasificar_var(monto)
        if estado != "Sin variación":
            alertas_causas.append({
                "variacion": titulo,
                "monto": monto,
                "estado": estado,
                "causas": CAUSAS_GUIA[key] if estado == "Desfavorable" else ["Ejecución más eficiente o compra por debajo del estándar predeterminado."],
            })

    return {
        "nombre": data.get("nombre", ""),
        "producto": data.get("producto", ""),
        "unidades_producidas": uds,
        "materiales": mats_res,
        "asientos_estandar": asientos_estandar,
        "asientos_real": asientos_real,
        "resumen_compras": {
            "total_estandar": tot_compra_estandar,
            "total_real": tot_compra_real,
            "var_precio_neta": tot_var_precio_compra,
            "estado_neto": _clasificar_var(tot_var_precio_compra),
            "var_cantidad_neta": tot_var_cantidad_mp,
        },
        "operaciones_mod": ops_res,
        "resumen_mod": {
            "horas_std_permitidas": tot_hs_std_permitidas,
            "horas_reales": tot_hr_mod,
            "mod_std_aplicada": tot_mod_std_aplicada,
            "mod_real": tot_mod_real,
            "var_salario": tot_var_salario,
            "var_eficiencia": tot_var_eficiencia_mod,
            "var_neta": tot_mod_real - tot_mod_std_aplicada,
        },
        "cif": {
            "capacidad_tipo": data.get("capacidad_tipo", "MEDIA"),
            "base_nop": data.get("base_nop_nombre", "Horas MOD"),
            "nop": nop,
            "cifpf": cifpf,
            "cifpv": cifpv,
            "cifp": cifp,
            "tst_f": tst_f,
            "tst_v": tst_v,
            "tst": tst,
            "cif_real": cif_real,
            "presup_flexible_hr": presup_flexible_hr,
            "cif_aplicado_std": cif_aplicado_std,
            "var_presupuesto": var_cif_presupuesto,
            "var_capacidad": var_cif_capacidad,
            "var_eficiencia": var_cif_eficiencia,
            "var_neta": var_cif_neta,
        },
        "tarjeta_estandar": {
            "mpd_unit": tot_mp_std_unit,
            "mod_unit": tot_mod_std_unit,
            "cif_unit": cif_std_unit,
            "costo_estandar_unitario": costo_estandar_unit,
            "costo_estandar_lote": costo_estandar_unit * uds,
        },
        "alertas_causas": alertas_causas,
    }


def export_estandar_excel(res: dict[str, Any], out_path: Path) -> Path:
    wb = openpyxl.Workbook()
    hdr_fill = PatternFill("solid", fgColor="1E3A5F")
    hdr_font = Font(bold=True, color="FFFFFF")

    ws1 = wb.active
    ws1.title = "Tarjeta_y_Materiales"
    t = res["tarjeta_estandar"]
    ws1.append(["TARJETA DE COSTO ESTÁNDAR UNITARIO", res.get("producto", "")])
    ws1.append(["MPD Estándar / u", round(t["mpd_unit"], 2)])
    ws1.append(["MOD Estándar / u", round(t["mod_unit"], 2)])
    ws1.append(["CIF Estándar / u", round(t["cif_unit"], 2)])
    ws1.append(["COSTO ESTÁNDAR TOTAL / u", round(t["costo_estandar_unitario"], 2)])
    ws1.append([])
    ws1.append(["Código", "Material", "Q Std/u", "P Std", "Q Comp.", "P Real", "Inv. Std", "Prov. Real", "Var. Precio", "Q Usada", "Q Permitida", "Var. Cantidad"])
    for c in range(1, 13):
        ws1.cell(7, c).fill = hdr_fill
        ws1.cell(7, c).font = hdr_font
    for m in res["materiales"]:
        ws1.append([
            m["codigo"], m["nombre"], m["q_std_unit"], m["p_std"], m["q_comprada"], m["p_real_compra"],
            round(m["inv_std_compra"], 2), round(m["prov_real_compra"], 2), round(m["var_precio_compra"], 2),
            m["q_usada"], m["q_std_permitida"], round(m["var_cantidad"], 2),
        ])

    ws2 = wb.create_sheet("Asientos_PUC_Kardex")
    ws2.append(["MÉTODO 1: KARDEX AL ESTÁNDAR", "", "", "", ""])
    ws2.append(["Material", "Cuenta PUC", "Débito", "Crédito", "Detalle"])
    for a in res["asientos_estandar"]:
        ws2.append([a["material"], a["cuenta"], round(a["debito"], 2), round(a["credito"], 2), a["detalle"]])
    ws2.append([])
    ws2.append(["MÉTODO 2: KARDEX AL REAL", "", "", "", ""])
    for a in res["asientos_real"]:
        ws2.append([a["material"], a["cuenta"], round(a["debito"], 2), round(a["credito"], 2), a["detalle"]])

    ws3 = wb.create_sheet("MOD_y_CIF_Variaciones")
    ws3.append(["Operación MOD", "H Base", "Holgura %", "H Std/u", "Tarifa Std", "Hs Permitidas", "H Reales", "Tarifa Real", "Var. Salario", "Var. Eficiencia"])
    for op in res["operaciones_mod"]:
        ws3.append([
            op["operacion"], op["h_base_unit"], op["holgura_pct"], round(op["h_std_unit"], 4), op["tarifa_std"],
            round(op["hs_permitidas"], 2), op["h_reales"], op["tarifa_real"], round(op["var_salario"], 2), round(op["var_eficiencia"], 2),
        ])
    ws3.append([])
    c = res["cif"]
    ws3.append(["TASAS Y VARIACIONES CIF", "Valor"])
    for lbl, val in [
        ("NOP Presupuestado", c["nop"]),
        ("TStF (Tasa Estándar Fija)", round(c["tst_f"], 4)),
        ("TStV (Tasa Estándar Variable)", round(c["tst_v"], 4)),
        ("TSt (Tasa Estándar Total)", round(c["tst"], 4)),
        ("CIF Real Total", round(c["cif_real"], 2)),
        ("CIF Aplicado al Estándar", round(c["cif_aplicado_std"], 2)),
        ("Variación Presupuesto CIF", round(c["var_presupuesto"], 2)),
        ("Variación Capacidad / Volumen CIF", round(c["var_capacidad"], 2)),
        ("Variación Eficiencia CIF", round(c["var_eficiencia"], 2)),
        ("Variación Neta CIF", round(c["var_neta"], 2)),
    ]:
        ws3.append([lbl, val])

    for ws in wb.worksheets:
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 38)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path
