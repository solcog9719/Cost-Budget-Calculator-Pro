# -*- coding: utf-8 -*-
"""Pruebas unitarias de los 4 nuevos motores del Mini-ERP de Costos Pro."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.departamentos import default_bicicletas_case, solve_departamentos
from engines.estandar_puc import default_compania_x_case, solve_estandar_puc
from engines.ordenes_integral import default_blacky_browny_case, solve_ordenes_integral
from engines.procesos import preset_peps_p1, preset_promedio_p2, preset_sin_ii, solve_procesos


def test_departamentos_bicicletas_exacto():
    res = solve_departamentos(default_bicicletas_case())
    assert abs(res["total_costes_primarios"] - 59_000_000.0) < 1e-4
    assert abs(res["coste_aprovisionamiento"] - 11_743_750.0) < 1e-4
    assert abs(res["coste_fabricacion"] - 30_381_250.0) < 1e-4
    assert abs(res["coste_distribucion"] - 9_125_000.0) < 1e-4
    assert abs(res["coste_administracion"] - 7_750_000.0) < 1e-4

    prod_tot = sum(p["coste_prod_total"] for p in res["productos"])
    assert abs(prod_tot - 106_622_471.66224581) < 1e-2
    assert abs(res["pyg"]["resultado_explotacion"] - 4_620_584.708025636) < 1e-2

    wip = res["escenario_wip"][0]
    assert abs(wip["val_terminadas"] - 44_946_311.82692308) < 1e-2
    assert abs(wip["val_wip"] - 3_862_680.4807692305) < 1e-2
    assert abs(wip["total_prod"] - 48_808_992.30769231) < 1e-2


def test_procesos_sin_ii_y_peps_y_promedio():
    r_sin = solve_procesos(preset_sin_ii())
    d1, d2 = r_sin["departamentos"]
    assert abs(d1["cue_propio"] - 15.85) < 1e-4
    assert abs(d2["cue_propio"] - 17.55) < 1e-4
    assert abs(r_sin["resumen_final"]["costo_unitario_final"] - 33.40) < 1e-4
    assert abs(r_sin["resumen_final"]["costo_total_terminadas"] - 835_000.0) < 1e-2
    assert abs(d1["costo_total_disponible"] - d1["costo_total_asignado"]) < 1e-2
    assert abs(d2["costo_total_disponible"] - d2["costo_total_asignado"]) < 1e-2

    r_prom = solve_procesos(preset_promedio_p2())
    p_d1, p_d2 = r_prom["departamentos"]
    assert abs(p_d1["cue_propio"] - 68.52) < 1e-4
    assert abs(p_d1["val_transferidas_acum"] - 1_918_560.0) < 1e-2
    assert abs(p_d1["costo_total_disponible"] - p_d1["costo_total_asignado"]) < 1e-2
    assert abs(p_d2["costo_total_disponible"] - p_d2["costo_total_asignado"]) < 1e-2

    r_peps = solve_procesos(preset_peps_p1())
    f_d1, f_d2 = r_peps["departamentos"]
    assert abs(f_d1["cue_propio"] - 200.0) < 1e-4
    assert abs(f_d1["val_transferidas_acum"] - 2_000_000.0) < 1e-2
    assert abs(f_d1["costo_total_disponible"] - f_d1["costo_total_asignado"]) < 1e-2
    assert abs(f_d2["costo_total_disponible"] - f_d2["costo_total_asignado"]) < 1e-2


def test_ordenes_integral_blacky_browny():
    res = solve_ordenes_integral(default_blacky_browny_case())
    assert abs(res["kardex"]["consumo_total_val"] - 102_279.44) < 0.05
    assert abs(res["kardex"]["saldo_final_val"] - 10_600.56) < 0.05
    assert abs(res["totales_mo"]["MOD"] - 17_433.86) < 0.05
    assert abs(res["totales_mo"]["MOI"] - 15_171.13) < 0.05
    assert abs(res["cif_real_total"] - 37_651.13) < 0.05
    assert abs(res["estado_costos"]["costo_produccion"] - 157_364.43) < 0.05
    assert abs(res["estado_costos"]["costo_unitario"] - 2.34872) < 1e-3
    assert abs(res["estado_costos"]["costo_ventas"] - 147_969.53) < 0.10
    assert len(res["ordenes"]) == 2
    assert abs(res["cif_aplicado_total"] - (17_433.8583 * 2.15)) < 0.5


def test_estandar_puc_compania_x():
    res = solve_estandar_puc(default_compania_x_case())
    rc = res["resumen_compras"]
    # Compra real: 200,000 + 155,000 + 27,000 = 382,000
    assert abs(rc["total_real"] - 382_000.0) < 1e-2
    # Compra estándar: 200,000 + 150,000 + 30,000 = 380,000 -> variación neta +2,000 desfavorable
    assert abs(rc["total_estandar"] - 380_000.0) < 1e-2
    assert abs(rc["var_precio_neta"] - 2_000.0) < 1e-2

    # Cuadre 3 variaciones CIF = CIF Real - CIF Aplicado al Estándar
    c = res["cif"]
    suma_vars = c["var_presupuesto"] + c["var_capacidad"] + c["var_eficiencia"]
    assert abs(suma_vars - c["var_neta"]) < 1e-2
    assert abs(c["tst"] - (c["tst_f"] + c["tst_v"])) < 1e-6
