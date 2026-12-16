"""Automated tests for Calculadora de Costos y Presupuestos Pro."""

from __future__ import annotations

import openpyxl
from PIL import Image
import pytest

from engine.costing import (
    calc_labor_hourly_rate,
    calc_monthly_fixed_cost,
    calc_prestacional_factor,
    calc_product_costing,
    calc_sales_budget_and_breakeven,
    calc_supply_unit_prices,
    calc_workdays_summary,
)
from engine.storage import CostingRepository


def test_supply_and_fixed_cost_formulas():
    sin_e, con_e = calc_supply_unit_prices(35000.0, 5000.0, 0.12)
    assert sin_e == pytest.approx(7.0, rel=1e-9)
    assert con_e == pytest.approx(7.84, rel=1e-9)

    assert calc_monthly_fixed_cost(20000.0, "semanal") == pytest.approx(85714.285714, rel=1e-5)
    assert calc_monthly_fixed_cost(100000.0, "quincenal") == pytest.approx(200000.0)
    assert calc_monthly_fixed_cost(1200000.0, "anual") == pytest.approx(100000.0)


def test_prestacional_factor_and_workdays_modes():
    fac = calc_prestacional_factor()
    assert fac["prestaciones"] == pytest.approx(0.21833333, abs=1e-6)
    assert fac["seguridad_social"] == pytest.approx(0.25544, abs=1e-6)
    assert fac["factor_prestacional"] == pytest.approx(1.47377333, abs=1e-6)

    wd_corr = calc_workdays_summary(horas_dia=6.0, modo_dias="corregido")
    assert wd_corr["dias_habiles_anuales"] == 243

    wd_sheet = calc_workdays_summary(horas_dia=6.0, modo_dias="exacto_sheets")
    assert wd_sheet["dias_habiles_anuales"] == 122
    assert wd_sheet["media_neta_mensual"] == 61.0

    rates = calc_labor_hourly_rate(500000.0, wd_sheet["media_neta_mensual"], fac["factor_prestacional"])
    assert rates["valor_hora_sin_factor"] == pytest.approx(8196.72, abs=0.05)
    assert rates["valor_hora_con_factor"] == pytest.approx(12080.11, abs=0.05)


def test_product_costing_margin_vs_markup_and_breakeven():
    items = [
        {"element_type": "ING", "item_name": "Carne", "quantity": 100.0, "unit_cost": 100.0},
        {"element_type": "EMQ", "item_name": "Caja", "quantity": 1.0, "unit_cost": 1223.87},
    ]
    res_markup = calc_product_costing(items, 0.40, pricing_mode="markup")
    assert res_markup["cpt"] == pytest.approx(11223.87)
    assert res_markup["precio_venta"] == pytest.approx(15713.418, abs=0.01)

    res_margin = calc_product_costing(items, 0.40, pricing_mode="margin")
    assert res_margin["precio_venta"] == pytest.approx(18706.45, abs=0.01)
    assert res_margin["margen_real_venta"] == pytest.approx(0.40, abs=1e-6)

    be = calc_sales_budget_and_breakeven(
        [{"name": "P1", "qty_monthly": 200.0, "price": 20000.0, "cpt": 12000.0}],
        total_fixed_monthly=1600000.0,
    )
    assert be["total_revenue"] == pytest.approx(4000000.0)
    assert be["total_contribution"] == pytest.approx(1600000.0)
    assert be["net_operating_profit"] == pytest.approx(0.0)
    assert be["breakeven_units"] == pytest.approx(200.0)


def test_repository_seed_images_and_excel_export(tmp_path):
    repo = CostingRepository(tmp_path)
    prods = repo.list_products()
    assert len(prods) == 14
    assert len(repo.list_supplies()) == 24
    assert len(repo.list_sales()) == 102

    # Create sample PNG logo & product photo
    logo_src = tmp_path / "sample_logo.png"
    prod_src = tmp_path / "sample_prod.png"
    Image.new("RGB", (120, 120), color=(37, 99, 235)).save(logo_src)
    Image.new("RGB", (240, 180), color=(16, 185, 129)).save(prod_src)

    logo_rel = repo.save_logo(logo_src)
    assert repo.resolve_media_path(logo_rel) is not None

    photo_rel = repo.save_product_photo(prod_src)
    repo.update_product_photo(prods[0]["id"], photo_rel)
    updated = repo.get_product(prods[0]["id"])
    assert updated is not None
    assert repo.resolve_media_path(updated["photo_rel_path"]) is not None

    xlsx_out = tmp_path / "export_test.xlsx"
    repo.export_excel(xlsx_out)
    assert xlsx_out.is_file()
    wb = openpyxl.load_workbook(xlsx_out)
    for sheet in (
        "RESUMEN_PRODUCTOS",
        "RECETAS_BOM",
        "MANO_DE_OBRA",
        "COSTOS_FIJOS",
        "LIBRO_COMPRAS",
        "KARDEX_RESUMEN",
        "VENTAS_POS",
        "ESTADOS_FINANCIEROS",
    ):
        assert sheet in wb.sheetnames


def test_kardex_weighted_average():
    from engine.kardex import compute_kardex_for_supply

    movs = [
        {"id": 1, "fecha": "2026-06-01", "mov_type": "ENT", "supply_name": "Lomo fino", "cantidad": 100.0, "compras": 900.0, "fletes": 100.0},
        {"id": 2, "fecha": "2026-06-02", "mov_type": "ENT", "supply_name": "Lomo fino", "cantidad": 100.0, "compras": 2000.0, "fletes": 0.0},
        {"id": 3, "fecha": "2026-06-03", "mov_type": "SAL", "supply_name": "Lomo fino", "cantidad": 50.0, "compras": 0.0, "fletes": 0.0},
    ]
    kd = compute_kardex_for_supply("Lomo fino", movs)
    assert kd["cpp_actual"] == pytest.approx(15.0)
    assert kd["stock_actual"] == pytest.approx(150.0)
    assert kd["total_out_val"] == pytest.approx(750.0)
    assert kd["valor_inventario"] == pytest.approx(2250.0)


def test_scenarios_and_cvu_model(tmp_path):
    from engine.scenarios_cvu import compute_cvu_model, simulate_cost_quantity_scenarios

    repo = CostingRepository(tmp_path)
    prods = repo.list_products()
    sim = simulate_cost_quantity_scenarios(prods, global_price_pct=0.10, global_qty_pct=0.0)
    assert len(sim["rows"]) == 14
    assert sim["avg_delta_cpt_pct"] == pytest.approx(0.10, rel=1e-4)

    fc_sum = repo.get_fixed_costs_summary()
    cvu = compute_cvu_model(prods, fc_sum["total_mensual"], period_label="Mensual", target_profit=1_000_000.0)
    assert cvu["pe_profit_check"] == pytest.approx(0.0, abs=1e-4)
    assert cvu["pe_total_revenue"] > 0
    assert cvu["target_revenue_needed"] > cvu["pe_total_revenue"]


def test_accounting_and_3_statements_balance(tmp_path):
    repo = CostingRepository(tmp_path)
    fs0 = repo.get_financial_statements()
    assert abs(fs0["balance_sheet"]["sumas_iguales"]) < 1e-4
    assert fs0["income_statement"]["ventas_netas"] == pytest.approx(3_552_500.0)

    # Record a purchase on credit, a cash sale with Kardex deduction, and a fixed-cost payment
    repo.record_purchase("2026-07-10", "Lomo fino", "ING", "fazenda", 500.0, 48000.0, 2000.0, "credito", "Gramos", "FC-999")
    prods = repo.list_products()
    repo.record_sale("2026-07-11", "Carlos", "nequi", prods[0]["id"], 2.0, prods[0]["precio_venta"], 0.0, auto_deduct_kardex=True)
    repo.record_fixed_cost_payment("2026-07-11", "alquileres", "Arriendo extra", 300000.0, "efectivo", "Pagado")

    fs1 = repo.get_financial_statements()
    assert abs(fs1["balance_sheet"]["sumas_iguales"]) < 1e-4
    tot_debe = sum(j["debe"] for j in fs1["journal"])
    tot_haber = sum(j["haber"] for j in fs1["journal"])
    assert tot_debe == pytest.approx(tot_haber, abs=1e-4)


def test_i18n_8_languages_completeness_and_prefs(tmp_path):
    from engine.i18n import STRINGS, UI_LANGUAGES, load_ui_lang_pref, save_ui_lang_pref, tr

    assert len(UI_LANGUAGES) == 8
    es_keys = set(STRINGS["es"].keys())
    for name, code in UI_LANGUAGES.items():
        assert code in STRINGS, f"Missing language code {code} ({name})"
        assert set(STRINGS[code].keys()) == es_keys, f"Key mismatch for {code}"
        for k in es_keys:
            es_val = STRINGS["es"][k]
            cur_val = STRINGS[code][k]
            if isinstance(es_val, list):
                assert isinstance(cur_val, list) and len(cur_val) == len(es_val), f"{code}.{k} len mismatch"
        assert len(tr(code, "tabs")) == 10

    assert load_ui_lang_pref(tmp_path) == "Español"
    save_ui_lang_pref(tmp_path, "日本語")
    assert load_ui_lang_pref(tmp_path) == "日本語"
