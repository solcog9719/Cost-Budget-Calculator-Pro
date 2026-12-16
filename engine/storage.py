"""SQLite repository, managed image assets (product photos + business logo), and Excel I/O."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import sqlite3
from typing import Any
import uuid

import openpyxl
from openpyxl.drawing.image import Image as XlImage
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image

from engine.accounting import build_financial_statements
from engine.costing import (
    DEFAULT_CALENDAR,
    DEFAULT_PRESTACIONAL,
    calc_labor_hourly_rate,
    calc_monthly_fixed_cost,
    calc_prestacional_factor,
    calc_product_costing,
    calc_supply_unit_prices,
    calc_workdays_summary,
)
from engine.kardex import compute_kardex_for_supply, summarize_inventory_and_purchases

DEFAULT_CIF_BASES: list[dict[str, Any]] = [
    {"unidad": "Gramos de carne", "volumen_mensual": 150000.0},
    {"unidad": "Clientes", "volumen_mensual": 500.0},
    {"unidad": "Platos vendidos", "volumen_mensual": 1000.0},
]

SEED_JSON_PATH = Path(__file__).resolve().parent.parent / "data" / "seed_barrilazo.json"


class CostingRepository:
    """Thread-safe local SQLite + media repository for Calculadora de Costos Pro."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.data_dir = self.base_dir / "data"
        self.media_dir = self.data_dir / "media"
        self.logos_dir = self.media_dir / "logos"
        self.photos_dir = self.media_dir / "productos"
        for d in (self.data_dir, self.media_dir, self.logos_dir, self.photos_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "costeo_barril.db"
        self._init_schema()
        self._seed_if_empty()

    def _conn(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def _init_schema(self) -> None:
        with self._conn() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS business_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    business_name TEXT NOT NULL,
                    currency_symbol TEXT NOT NULL,
                    logo_rel_path TEXT,
                    pricing_mode TEXT NOT NULL,
                    workdays_mode TEXT NOT NULL,
                    horas_dia REAL NOT NULL,
                    prestacional_json TEXT NOT NULL,
                    calendar_json TEXT NOT NULL,
                    cif_bases_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS supplies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correlativo INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    name TEXT NOT NULL,
                    precio_lote REAL NOT NULL,
                    unidades_lote REAL NOT NULL,
                    margen_error REAL NOT NULL,
                    unidad_medida TEXT NOT NULL,
                    UNIQUE(category, name)
                );

                CREATE TABLE IF NOT EXISTS labor_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correlativo INTEGER NOT NULL,
                    departamento TEXT NOT NULL UNIQUE,
                    salario REAL NOT NULL,
                    empleados INTEGER NOT NULL,
                    dias_ausencia REAL NOT NULL,
                    horas_dia REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS fixed_costs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correlativo INTEGER NOT NULL,
                    tipo TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    importe REAL NOT NULL,
                    frecuencia TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correlativo INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    margen_objetivo REAL NOT NULL,
                    photo_rel_path TEXT,
                    notes TEXT DEFAULT '',
                    planned_monthly_qty REAL DEFAULT 100.0,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS product_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                    element_type TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    unit_cost REAL NOT NULL,
                    unit_label TEXT NOT NULL,
                    departamento TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS accounting_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    caja_inicial REAL NOT NULL,
                    banco_inicial REAL NOT NULL,
                    equipos_bruto REAL NOT NULL,
                    depreciacion_acum_inicial REAL NOT NULL,
                    depreciacion_periodo REAL NOT NULL,
                    obligaciones_financieras REAL NOT NULL,
                    tasa_impuestos REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sales_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL,
                    cliente TEXT NOT NULL,
                    medio_pago TEXT NOT NULL,
                    product_id INTEGER,
                    product_name TEXT NOT NULL,
                    categoria TEXT NOT NULL,
                    cantidad REAL NOT NULL,
                    precio_unitario REAL NOT NULL,
                    descuento REAL NOT NULL,
                    costo_unitario REAL NOT NULL,
                    costo_kardex REAL NOT NULL DEFAULT 0.0
                );

                CREATE TABLE IF NOT EXISTS inventory_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL,
                    mov_type TEXT NOT NULL,
                    supply_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    proveedor TEXT NOT NULL,
                    documento TEXT NOT NULL,
                    cantidad REAL NOT NULL,
                    compras REAL NOT NULL,
                    fletes REAL NOT NULL,
                    medio_pago TEXT NOT NULL,
                    unidad_medida TEXT NOT NULL,
                    sale_id INTEGER REFERENCES sales_entries(id) ON DELETE CASCADE,
                    sign REAL NOT NULL DEFAULT 1.0,
                    nota TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS fixed_cost_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    importe REAL NOT NULL,
                    medio_pago TEXT NOT NULL,
                    estado TEXT NOT NULL,
                    nota TEXT DEFAULT ''
                );
                """
            )

    def _seed_if_empty(self) -> None:
        with self._conn() as con:
            cfg = con.execute("SELECT id FROM business_config WHERE id = 1").fetchone()
            if not cfg:
                con.execute(
                    """
                    INSERT INTO business_config
                    (id, business_name, currency_symbol, logo_rel_path, pricing_mode, workdays_mode,
                     horas_dia, prestacional_json, calendar_json, cif_bases_json)
                    VALUES (1, ?, '$', NULL, 'margin', 'corregido', 6.0, ?, ?, ?)
                    """,
                    (
                        "El Barril — Costeo, Kardex & Contabilidad Pro",
                        json.dumps(DEFAULT_PRESTACIONAL),
                        json.dumps(DEFAULT_CALENDAR),
                        json.dumps(DEFAULT_CIF_BASES),
                    ),
                )

            acfg = con.execute("SELECT id FROM accounting_config WHERE id = 1").fetchone()
            if not acfg:
                con.execute(
                    """
                    INSERT INTO accounting_config
                    (id, caja_inicial, banco_inicial, equipos_bruto, depreciacion_acum_inicial,
                     depreciacion_periodo, obligaciones_financieras, tasa_impuestos)
                    VALUES (1, 2000000.0, 5000000.0, 18000000.0, 1200000.0, 50000.0, 0.0, 0.19)
                    """
                )

            sup_cnt = con.execute("SELECT COUNT(*) FROM supplies").fetchone()[0]
            if sup_cnt == 0 and SEED_JSON_PATH.is_file():
                self._apply_barrilazo_seed(con, clear_existing=False)
                return

            if sup_cnt == 0:
                seed_supplies = [
                    (1, "ING", "Carne de Burra", 35000.0, 5000.0, 0.12, "Gramos"),
                    (2, "EMQ", "Palillos de madera", 2500.0, 250.0, 0.02, "Unidad"),
                    (3, "BD", "PepsiCola", 2000.0, 250.0, 0.02, "Unidad"),
                ]
                con.executemany(
                    """
                    INSERT INTO supplies
                    (correlativo, category, name, precio_lote, unidades_lote, margen_error, unidad_medida)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    seed_supplies,
                )

            lab_cnt = con.execute("SELECT COUNT(*) FROM labor_roles").fetchone()[0]
            if lab_cnt == 0:
                con.execute(
                    """
                    INSERT INTO labor_roles (correlativo, departamento, salario, empleados, dias_ausencia, horas_dia)
                    VALUES (1, 'Auxiliar de cocina', 500000.0, 1, 0.0, 6.0)
                    """
                )

            fc_cnt = con.execute("SELECT COUNT(*) FROM fixed_costs").fetchone()[0]
            if fc_cnt == 0:
                con.execute(
                    """
                    INSERT INTO fixed_costs (correlativo, tipo, concepto, importe, frecuencia)
                    VALUES (1, 'limpieza de equipos de cocina', 'Equipos de cocina', 20000.0, 'semanal')
                    """
                )

            prod_cnt = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if prod_cnt == 0:
                self._seed_default_products(con)

    def _apply_barrilazo_seed(self, con: sqlite3.Connection, clear_existing: bool = True) -> None:
        data = json.loads(SEED_JSON_PATH.read_text(encoding="utf-8"))
        if clear_existing:
            con.executescript(
                """
                DELETE FROM inventory_movements;
                DELETE FROM sales_entries;
                DELETE FROM fixed_cost_payments;
                DELETE FROM product_items;
                DELETE FROM products;
                DELETE FROM fixed_costs;
                DELETE FROM labor_roles;
                DELETE FROM supplies;
                """
            )

        for s in data.get("supplies", []):
            con.execute(
                """
                INSERT OR IGNORE INTO supplies
                (correlativo, category, name, precio_lote, unidades_lote, margen_error, unidad_medida)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (s["correlativo"], s["category"], s["name"], s["precio_lote"], s["unidades_lote"], s["margen_error"], s["unidad_medida"]),
            )

        for r in data.get("labor_roles", []):
            con.execute(
                """
                INSERT OR IGNORE INTO labor_roles
                (correlativo, departamento, salario, empleados, dias_ausencia, horas_dia)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (r["correlativo"], r["departamento"], r["salario"], r["empleados"], r["dias_ausencia"], r["horas_dia"]),
            )

        for fc in data.get("fixed_costs", []):
            con.execute(
                """
                INSERT INTO fixed_costs (correlativo, tipo, concepto, importe, frecuencia)
                VALUES (?, ?, ?, ?, ?)
                """,
                (fc["correlativo"], fc["tipo"], fc["concepto"], fc["importe"], fc["frecuencia"]),
            )
            prom = calc_monthly_fixed_cost(float(fc["importe"]), fc["frecuencia"])
            con.execute(
                """
                INSERT INTO fixed_cost_payments (fecha, tipo, concepto, importe, medio_pago, estado, nota)
                VALUES ('2026-06-30', ?, ?, ?, 'banco', 'Pagado', 'Causacion mensual base BARRILAZO')
                """,
                (fc["tipo"], fc["concepto"], prom),
            )

        prod_map: dict[str, tuple[int, str, float, list[dict[str, Any]]]] = {}
        for p in data.get("products", []):
            cur = con.execute(
                """
                INSERT INTO products (correlativo, name, category, margen_objetivo, photo_rel_path, planned_monthly_qty)
                VALUES (?, ?, ?, ?, NULL, ?)
                """,
                (p["correlativo"], p["name"], p["category"], p["margen_objetivo"], p["planned_monthly_qty"]),
            )
            pid = int(cur.lastrowid)
            items = p.get("items", [])
            for it in items:
                con.execute(
                    """
                    INSERT INTO product_items
                    (product_id, element_type, item_name, quantity, unit_cost, unit_label, departamento)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (pid, it["element_type"], it["item_name"], it["quantity"], it["unit_cost"], it["unit_label"], it["departamento"]),
                )
            cpt = sum(float(x["quantity"]) * float(x["unit_cost"]) for x in items)
            prod_map[p["name"].strip().lower()] = (pid, p["category"], cpt, items)

        # Seed purchases chronologically before sales exits so Kardex has stock to consume
        for idx, pur in enumerate(data.get("purchases", []), start=1):
            con.execute(
                """
                INSERT INTO inventory_movements
                (fecha, mov_type, supply_name, category, proveedor, documento, cantidad, compras, fletes, medio_pago, unidad_medida, sign, nota)
                VALUES ('2026-06-01', 'ENT', ?, ?, ?, ?, ?, ?, ?, 'banco', ?, 1.0, 'Compra inicial BARRILAZO')
                """,
                (
                    pur["supply_name"],
                    pur["category"],
                    pur["proveedor"],
                    f"FC-{idx:03d}",
                    pur["cantidad"],
                    pur["compras"],
                    pur["fletes"],
                    pur["unidad_medida"],
                ),
            )

        for sl in data.get("sales", []):
            pinfo = prod_map.get(sl["product_name"].strip().lower())
            pid = pinfo[0] if pinfo else None
            cpt = pinfo[2] if pinfo else 0.0
            items = pinfo[3] if pinfo else []
            cur = con.execute(
                """
                INSERT INTO sales_entries
                (fecha, cliente, medio_pago, product_id, product_name, categoria, cantidad, precio_unitario, descuento, costo_unitario, costo_kardex)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0)
                """,
                (
                    sl["fecha"],
                    sl["cliente"],
                    sl["medio_pago"],
                    pid,
                    sl["product_name"],
                    sl["categoria"],
                    sl["cantidad"],
                    sl["precio_unitario"],
                    sl["descuento"],
                    cpt,
                ),
            )
            sid = int(cur.lastrowid)
            for it in items:
                if it["element_type"] in ("ING", "EMQ", "BD"):
                    con.execute(
                        """
                        INSERT INTO inventory_movements
                        (fecha, mov_type, supply_name, category, proveedor, documento, cantidad, compras, fletes, medio_pago, unidad_medida, sale_id, sign, nota)
                        VALUES (?, 'SAL', ?, ?, 'Consumo POS', ?, ?, 0.0, 0.0, ?, ?, ?, -1.0, ?)
                        """,
                        (
                            sl["fecha"],
                            it["item_name"],
                            it["element_type"],
                            f"VTA-{sid:04d}",
                            float(it["quantity"]) * float(sl["cantidad"]),
                            sl["medio_pago"],
                            it["unit_label"],
                            sid,
                            sl["product_name"],
                        ),
                    )

    def restore_barrilazo_seed(self) -> None:
        if not SEED_JSON_PATH.is_file():
            raise FileNotFoundError(f"No existe {SEED_JSON_PATH}")
        with self._conn() as con:
            self._apply_barrilazo_seed(con, clear_existing=True)

    def _seed_default_products(self, con: sqlite3.Connection) -> None:
        products_data = [
            (
                1,
                "Chorizo santorrosano",
                "Entradas",
                0.40,
                160.0,
                [
                    ("ING", "Bollo limpio", 0.25, 3300.0, "Unidad", "Cocina"),
                    ("ING", "Chorizo Santorrosano", 100.0, 56.24, "Gramos", "Cocina"),
                    ("ING", "Carbon ", 30.0, 10.34, "Gramos", "Cocina"),
                    ("ING", "Salsa BBQ", 20.0, 25.2, "Gramos", "Cocina"),
                    ("ING", "Limones", 1.0, 440.0, "Unidad", "Cocina"),
                    ("EMQ", "Bandeja de icopor", 1.0, 352.0, "Unidad", "Cocina"),
                    ("EMQ", "Papel antigrasa", 1.0, 101.2, "Unidad", "Cocina"),
                    ("EMQ", "Palillos de madera", 2.0, 110.0, "Unidad", "Cocina"),
                    ("EMQ", "Servilleta", 4.0, 51.33, "Unidad", "Cocina"),
                    ("EMQ", "Sobres de salsa de tomate", 1.0, 258.82, "Unidad", "Cocina"),
                    ("BD", "Gaseosa coca cola", 1.0, 2383.33, "Unidades", "Atencion al cliente"),
                ],
            ),
            (
                2,
                "Chorizo de cerdo 100 gramos",
                "Entradas",
                0.40,
                140.0,
                [
                    ("ING", "Bollo limpio", 0.20, 3300.0, "Unidad", "Cocina"),
                    ("ING", "Chorizo artesanal de cerdo", 100.0, 56.83, "Gramos", "Cocina"),
                    ("ING", "Carbon ", 30.0, 10.34, "Gramos", "Cocina"),
                    ("ING", "Salsa BBQ", 15.0, 25.2, "Gramos", "Cocina"),
                    ("ING", "Limones", 1.0, 440.0, "Unidad", "Cocina"),
                    ("EMQ", "Bandeja de icopor", 1.0, 352.0, "Unidad", "Cocina"),
                    ("EMQ", "Papel antigrasa", 1.0, 101.2, "Unidad", "Cocina"),
                    ("EMQ", "Palillos de madera", 2.0, 110.0, "Unidad", "Cocina"),
                    ("EMQ", "Servilleta", 4.0, 51.33, "Unidad", "Cocina"),
                    ("EMQ", "Sobres de salsa de tomate", 1.0, 258.82, "Unidad", "Cocina"),
                    ("BD", "Gaseosa coca cola", 1.0, 2383.33, "Unidades", "Atencion al cliente"),
                ],
            ),
            (
                3,
                "PICADA DE MUERTO",
                "Especialidades",
                0.44,
                95.0,
                [
                    ("ING", "Chicarron", 250.0, 30.054644808743173, "Gramos", "Cocina"),
                    ("ING", "Carne de momia", 400.0, 46.36, "Gramos", "Cocina"),
                    ("EMQ", "Palillos de madera", 4.0, 110.0, "Unidad", "Cocina"),
                ],
            ),
        ]
        for corr, name, cat, margin, planned, items in products_data:
            cur = con.execute(
                """
                INSERT INTO products (correlativo, name, category, margen_objetivo, photo_rel_path, planned_monthly_qty)
                VALUES (?, ?, ?, ?, NULL, ?)
                """,
                (corr, name, cat, margin, planned),
            )
            pid = cur.lastrowid
            for el, iname, qty, uc, ulabel, dpto in items:
                con.execute(
                    """
                    INSERT INTO product_items (product_id, element_type, item_name, quantity, unit_cost, unit_label, departamento)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (pid, el, iname, qty, uc, ulabel, dpto),
                )

    # ------------------------------------------------------------------ Config & Media
    def get_config(self) -> dict[str, Any]:
        with self._conn() as con:
            row = con.execute("SELECT * FROM business_config WHERE id = 1").fetchone()
            return {
                "business_name": row["business_name"],
                "currency_symbol": row["currency_symbol"],
                "logo_rel_path": row["logo_rel_path"],
                "pricing_mode": row["pricing_mode"],
                "workdays_mode": row["workdays_mode"],
                "horas_dia": float(row["horas_dia"]),
                "prestacional": json.loads(row["prestacional_json"]),
                "calendar": json.loads(row["calendar_json"]),
                "cif_bases": json.loads(row["cif_bases_json"]),
            }

    def update_config(self, **kwargs: Any) -> None:
        cfg = self.get_config()
        cfg.update(kwargs)
        with self._conn() as con:
            con.execute(
                """
                UPDATE business_config
                SET business_name = ?, currency_symbol = ?, logo_rel_path = ?, pricing_mode = ?,
                    workdays_mode = ?, horas_dia = ?, prestacional_json = ?, calendar_json = ?, cif_bases_json = ?
                WHERE id = 1
                """,
                (
                    cfg["business_name"],
                    cfg["currency_symbol"],
                    cfg["logo_rel_path"],
                    cfg["pricing_mode"],
                    cfg["workdays_mode"],
                    float(cfg["horas_dia"]),
                    json.dumps(cfg["prestacional"]),
                    json.dumps(cfg["calendar"]),
                    json.dumps(cfg["cif_bases"]),
                ),
            )

    def resolve_media_path(self, rel_path: str | None) -> Path | None:
        if not rel_path:
            return None
        p = self.media_dir / rel_path
        return p if p.is_file() else None

    def save_logo(self, src_path: str | Path) -> str:
        src = Path(src_path)
        ext = src.suffix.lower() or ".png"
        # Validate readable image via Pillow and copy managed file
        with Image.open(src) as im:
            im.verify()
        fname = f"logo_{uuid.uuid4().hex[:10]}{ext}"
        dest = self.logos_dir / fname
        shutil.copy2(src, dest)
        rel = f"logos/{fname}"
        self.update_config(logo_rel_path=rel)
        return rel

    def clear_logo(self) -> None:
        self.update_config(logo_rel_path=None)

    def save_product_photo(self, src_path: str | Path) -> str:
        src = Path(src_path)
        ext = src.suffix.lower() or ".png"
        with Image.open(src) as im:
            im.verify()
        fname = f"prod_{uuid.uuid4().hex[:12]}{ext}"
        dest = self.photos_dir / fname
        shutil.copy2(src, dest)
        return f"productos/{fname}"

    # ------------------------------------------------------------------ Supplies CRUD
    def list_supplies(self, category: str | None = None) -> list[dict[str, Any]]:
        with self._conn() as con:
            if category:
                rows = con.execute(
                    "SELECT * FROM supplies WHERE category = ? ORDER BY correlativo, id", (category,)
                ).fetchall()
            else:
                rows = con.execute("SELECT * FROM supplies ORDER BY category, correlativo, id").fetchall()
        out = []
        for r in rows:
            sin_e, con_e = calc_supply_unit_prices(r["precio_lote"], r["unidades_lote"], r["margen_error"])
            out.append(
                {
                    "id": r["id"],
                    "correlativo": r["correlativo"],
                    "category": r["category"],
                    "name": r["name"],
                    "precio_lote": float(r["precio_lote"]),
                    "unidades_lote": float(r["unidades_lote"]),
                    "precio_sin_error": sin_e,
                    "margen_error": float(r["margen_error"]),
                    "precio_con_error": con_e,
                    "unidad_medida": r["unidad_medida"],
                }
            )
        return out

    def save_supply(
        self,
        category: str,
        name: str,
        precio_lote: float,
        unidades_lote: float,
        margen_error: float,
        unidad_medida: str,
        supply_id: int | None = None,
    ) -> int:
        name_clean = name.strip()
        if not name_clean:
            raise ValueError("El nombre del insumo es obligatorio.")
        with self._conn() as con:
            if supply_id is None:
                mx = con.execute("SELECT COALESCE(MAX(correlativo), 0) FROM supplies WHERE category = ?", (category,)).fetchone()[0]
                cur = con.execute(
                    """
                    INSERT INTO supplies
                    (correlativo, category, name, precio_lote, unidades_lote, margen_error, unidad_medida)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (mx + 1, category, name_clean, float(precio_lote), float(unidades_lote), float(margen_error), unidad_medida.strip() or "Unidad"),
                )
                return int(cur.lastrowid)
            con.execute(
                """
                UPDATE supplies
                SET category = ?, name = ?, precio_lote = ?, unidades_lote = ?, margen_error = ?, unidad_medida = ?
                WHERE id = ?
                """,
                (category, name_clean, float(precio_lote), float(unidades_lote), float(margen_error), unidad_medida.strip() or "Unidad", supply_id),
            )
            return int(supply_id)

    def delete_supply(self, supply_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM supplies WHERE id = ?", (supply_id,))

    # ------------------------------------------------------------------ Labor MOD CRUD
    def list_labor_roles(self) -> list[dict[str, Any]]:
        cfg = self.get_config()
        fac_info = calc_prestacional_factor(cfg["prestacional"])
        factor = fac_info["factor_prestacional"]
        with self._conn() as con:
            rows = con.execute("SELECT * FROM labor_roles ORDER BY correlativo, id").fetchall()

        out = []
        for r in rows:
            wd = calc_workdays_summary(
                cfg["calendar"],
                horas_dia=float(r["horas_dia"]),
                dias_ausencia=float(r["dias_ausencia"]),
                empleados=int(r["empleados"]),
                modo_dias=cfg["workdays_mode"],
            )
            rates = calc_labor_hourly_rate(float(r["salario"]), wd["media_neta_mensual"], factor)
            out.append(
                {
                    "id": r["id"],
                    "correlativo": r["correlativo"],
                    "departamento": r["departamento"],
                    "salario": float(r["salario"]),
                    "empleados": int(r["empleados"]),
                    "dias_ausencia": float(r["dias_ausencia"]),
                    "horas_dia": float(r["horas_dia"]),
                    "horas_mensuales_netas": wd["media_neta_mensual"],
                    "tasa_inasistencia": wd["tasa_inasistencia"],
                    "dias_habiles_anuales": wd["dias_habiles_anuales"],
                    "factor_prestacional": factor,
                    **rates,
                }
            )
        return out

    def save_labor_role(
        self,
        departamento: str,
        salario: float,
        empleados: int,
        dias_ausencia: float,
        horas_dia: float,
        role_id: int | None = None,
    ) -> int:
        dept = departamento.strip()
        if not dept:
            raise ValueError("El departamento / cargo es obligatorio.")
        with self._conn() as con:
            if role_id is None:
                mx = con.execute("SELECT COALESCE(MAX(correlativo), 0) FROM labor_roles").fetchone()[0]
                cur = con.execute(
                    """
                    INSERT INTO labor_roles (correlativo, departamento, salario, empleados, dias_ausencia, horas_dia)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (mx + 1, dept, float(salario), int(empleados), float(dias_ausencia), float(horas_dia)),
                )
                return int(cur.lastrowid)
            con.execute(
                """
                UPDATE labor_roles
                SET departamento = ?, salario = ?, empleados = ?, dias_ausencia = ?, horas_dia = ?
                WHERE id = ?
                """,
                (dept, float(salario), int(empleados), float(dias_ausencia), float(horas_dia), role_id),
            )
            return int(role_id)

    def delete_labor_role(self, role_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM labor_roles WHERE id = ?", (role_id,))

    # ------------------------------------------------------------------ Fixed Costs & CIF
    def list_fixed_costs(self) -> list[dict[str, Any]]:
        with self._conn() as con:
            rows = con.execute("SELECT * FROM fixed_costs ORDER BY correlativo, id").fetchall()
        out = []
        for r in rows:
            prom = calc_monthly_fixed_cost(float(r["importe"]), r["frecuencia"])
            out.append(
                {
                    "id": r["id"],
                    "correlativo": r["correlativo"],
                    "tipo": r["tipo"],
                    "concepto": r["concepto"],
                    "importe": float(r["importe"]),
                    "frecuencia": r["frecuencia"],
                    "promedio_mensual": prom,
                }
            )
        return out

    def get_fixed_costs_summary(self) -> dict[str, Any]:
        items = self.list_fixed_costs()
        total = sum(x["promedio_mensual"] for x in items)
        by_type: dict[str, float] = {}
        for x in items:
            by_type[x["tipo"]] = by_type.get(x["tipo"], 0.0) + x["promedio_mensual"]
        breakdown = [
            {
                "tipo": k,
                "importe_mensual": v,
                "distribucion": (v / total if total > 0 else 0.0),
            }
            for k, v in sorted(by_type.items(), key=lambda kv: kv[1], reverse=True)
        ]
        cfg = self.get_config()
        cif_rates = []
        for b in cfg["cif_bases"]:
            vol = float(b.get("volumen_mensual", 0.0))
            cif_rates.append(
                {
                    "unidad": str(b.get("unidad", "")),
                    "volumen_mensual": vol,
                    "tasa_cif": (total / vol if vol > 0 else 0.0),
                }
            )
        return {"items": items, "total_mensual": total, "breakdown": breakdown, "cif_rates": cif_rates}

    def save_fixed_cost(
        self,
        tipo: str,
        concepto: str,
        importe: float,
        frecuencia: str,
        fc_id: int | None = None,
    ) -> int:
        if not concepto.strip():
            raise ValueError("El concepto es obligatorio.")
        with self._conn() as con:
            if fc_id is None:
                mx = con.execute("SELECT COALESCE(MAX(correlativo), 0) FROM fixed_costs").fetchone()[0]
                cur = con.execute(
                    """
                    INSERT INTO fixed_costs (correlativo, tipo, concepto, importe, frecuencia)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (mx + 1, tipo.strip(), concepto.strip(), float(importe), frecuencia.strip().lower()),
                )
                return int(cur.lastrowid)
            con.execute(
                """
                UPDATE fixed_costs
                SET tipo = ?, concepto = ?, importe = ?, frecuencia = ?
                WHERE id = ?
                """,
                (tipo.strip(), concepto.strip(), float(importe), frecuencia.strip().lower(), fc_id),
            )
            return int(fc_id)

    def delete_fixed_cost(self, fc_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM fixed_costs WHERE id = ?", (fc_id,))

    # ------------------------------------------------------------------ Products & Recipes
    def list_products(self) -> list[dict[str, Any]]:
        cfg = self.get_config()
        pmode = cfg["pricing_mode"]
        with self._conn() as con:
            prods = con.execute("SELECT * FROM products ORDER BY correlativo DESC, id DESC").fetchall()
            items_rows = con.execute("SELECT * FROM product_items ORDER BY id").fetchall()

        by_pid: dict[int, list[dict[str, Any]]] = {}
        for ir in items_rows:
            by_pid.setdefault(ir["product_id"], []).append(
                {
                    "id": ir["id"],
                    "element_type": ir["element_type"],
                    "item_name": ir["item_name"],
                    "quantity": float(ir["quantity"]),
                    "unit_cost": float(ir["unit_cost"]),
                    "unit_label": ir["unit_label"],
                    "departamento": ir["departamento"] or "",
                }
            )

        out = []
        for p in prods:
            items = by_pid.get(p["id"], [])
            cost_res = calc_product_costing(items, float(p["margen_objetivo"]), pricing_mode=pmode)
            out.append(
                {
                    "id": p["id"],
                    "correlativo": p["correlativo"],
                    "name": p["name"],
                    "category": p["category"],
                    "margen_objetivo": float(p["margen_objetivo"]),
                    "photo_rel_path": p["photo_rel_path"],
                    "notes": p["notes"] or "",
                    "planned_monthly_qty": float(p["planned_monthly_qty"] or 0.0),
                    "items": items,
                    **cost_res,
                }
            )
        return out

    def get_product(self, product_id: int) -> dict[str, Any] | None:
        for p in self.list_products():
            if p["id"] == product_id:
                return p
        return None

    def save_product(
        self,
        name: str,
        category: str,
        margen_objetivo: float,
        items: list[dict[str, Any]],
        photo_rel_path: str | None = None,
        notes: str = "",
        planned_monthly_qty: float = 100.0,
        product_id: int | None = None,
    ) -> int:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("El nombre del producto es obligatorio.")
        with self._conn() as con:
            if product_id is None:
                mx = con.execute("SELECT COALESCE(MAX(correlativo), 0) FROM products").fetchone()[0]
                cur = con.execute(
                    """
                    INSERT INTO products
                    (correlativo, name, category, margen_objetivo, photo_rel_path, notes, planned_monthly_qty)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (mx + 1, clean_name, category.strip(), float(margen_objetivo), photo_rel_path, notes.strip(), float(planned_monthly_qty)),
                )
                pid = int(cur.lastrowid)
            else:
                pid = int(product_id)
                con.execute(
                    """
                    UPDATE products
                    SET name = ?, category = ?, margen_objetivo = ?, photo_rel_path = ?,
                        notes = ?, planned_monthly_qty = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (clean_name, category.strip(), float(margen_objetivo), photo_rel_path, notes.strip(), float(planned_monthly_qty), pid),
                )
                con.execute("DELETE FROM product_items WHERE product_id = ?", (pid,))

            for it in items:
                con.execute(
                    """
                    INSERT INTO product_items
                    (product_id, element_type, item_name, quantity, unit_cost, unit_label, departamento)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pid,
                        str(it.get("element_type", "ING")).upper(),
                        str(it.get("item_name", "")),
                        float(it.get("quantity", 0.0)),
                        float(it.get("unit_cost", 0.0)),
                        str(it.get("unit_label", "Unidad")),
                        str(it.get("departamento", "")),
                    ),
                )
            return pid

    def update_product_photo(self, product_id: int, photo_rel_path: str | None) -> None:
        with self._conn() as con:
            con.execute("UPDATE products SET photo_rel_path = ? WHERE id = ?", (photo_rel_path, product_id))

    def update_product_planned_qty(self, product_id: int, qty: float) -> None:
        with self._conn() as con:
            con.execute("UPDATE products SET planned_monthly_qty = ? WHERE id = ?", (float(qty), product_id))

    def delete_product(self, product_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM products WHERE id = ?", (product_id,))

    # ------------------------------------------------------------------ Excel Export
    def export_excel(self, dest_path: str | Path) -> Path:
        dest = Path(dest_path)
        wb = openpyxl.Workbook()
        hdr_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        hdr_font = Font(color="FFFFFF", bold=True, size=11)

        def style_header(ws, row_idx: int, ncols: int) -> None:
            for c in range(1, ncols + 1):
                cell = ws.cell(row=row_idx, column=c)
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

        cfg = self.get_config()
        prods = self.list_products()

        # 1. RESUMEN_PRODUCTOS (with embedded photos and business logo)
        ws1 = wb.active
        ws1.title = "RESUMEN_PRODUCTOS"
        ws1["B1"] = cfg["business_name"]
        ws1["B1"].font = Font(size=15, bold=True, color="1E3A5F")
        ws1["B2"] = f"Modo Precio: {cfg['pricing_mode']} | Modo Dias Habiles: {cfg['workdays_mode']}"

        logo_path = self.resolve_media_path(cfg.get("logo_rel_path"))
        if logo_path:
            try:
                xl_logo = XlImage(str(logo_path))
                xl_logo.width = 72
                xl_logo.height = 72
                ws1.add_image(xl_logo, "A1")
                ws1.row_dimensions[1].height = 30
                ws1.row_dimensions[2].height = 28
            except Exception:
                pass

        headers1 = [
            "ID",
            "Foto",
            "Producto",
            "Categoria",
            "Margen Objetivo",
            "Precio Venta",
            "CPT Total",
            "Utilidad Unit.",
            "Margen Real %",
            "Ingredientes",
            "Empaques",
            "Bebidas",
            "MOD",
            "CIF",
            "Meta Mensual (U)",
        ]
        start_r = 4
        for idx, h in enumerate(headers1, start=1):
            ws1.cell(row=start_r, column=idx, value=h)
        style_header(ws1, start_r, len(headers1))

        for i, p in enumerate(prods, start=start_r + 1):
            t = p["totales"]
            vals = [
                p["correlativo"],
                "",
                p["name"],
                p["category"],
                p["margen_objetivo"],
                p["precio_venta"],
                p["cpt"],
                p["utilidad_unitaria"],
                p["margen_real_venta"],
                t["ING"],
                t["EMQ"],
                t["BD"],
                t["MOD"],
                t["CIF"],
                p["planned_monthly_qty"],
            ]
            for c_idx, v in enumerate(vals, start=1):
                ws1.cell(row=i, column=c_idx, value=v)

            photo_p = self.resolve_media_path(p.get("photo_rel_path"))
            if photo_p:
                try:
                    xl_img = XlImage(str(photo_p))
                    xl_img.width = 64
                    xl_img.height = 48
                    ws1.add_image(xl_img, f"B{i}")
                    ws1.row_dimensions[i].height = 42
                except Exception:
                    pass

        for col_letter, w in [("A", 8), ("B", 13), ("C", 28), ("D", 16), ("E", 15), ("F", 15), ("G", 15), ("H", 15), ("I", 15)]:
            ws1.column_dimensions[col_letter].width = w

        # 2. RECETAS_BOM
        ws2 = wb.create_sheet("RECETAS_BOM")
        h2 = ["ID Prod", "Producto", "Elemento", "Insumo / Concepto", "Cantidad", "Costo Unitario", "Costo Total", "Unidad", "Departamento"]
        ws2.append(h2)
        style_header(ws2, 1, len(h2))
        for p in prods:
            for it in p["items"]:
                ws2.append(
                    [
                        p["correlativo"],
                        p["name"],
                        it["element_type"],
                        it["item_name"],
                        it["quantity"],
                        it["unit_cost"],
                        it["quantity"] * it["unit_cost"],
                        it["unit_label"],
                        it["departamento"],
                    ]
                )

        # 3. INSUMOS
        ws3 = wb.create_sheet("INSUMOS")
        h3 = ["ID", "Categoria", "Nombre", "Precio Lote", "Unidades Lote", "Unitario Sin Error", "Margen Error", "Unitario Con Error", "Unidad"]
        ws3.append(h3)
        style_header(ws3, 1, len(h3))
        for s in self.list_supplies():
            ws3.append(
                [
                    s["correlativo"],
                    s["category"],
                    s["name"],
                    s["precio_lote"],
                    s["unidades_lote"],
                    s["precio_sin_error"],
                    s["margen_error"],
                    s["precio_con_error"],
                    s["unidad_medida"],
                ]
            )

        # 4. MANO_DE_OBRA
        ws4 = wb.create_sheet("MANO_DE_OBRA")
        h4 = ["ID", "Departamento / Cargo", "Salario", "Empleados", "Horas/Dia", "Horas Netas/Mes", "Factor Prestacional", "Valor Hora Sin Factor", "Valor Hora Con Factor"]
        ws4.append(h4)
        style_header(ws4, 1, len(h4))
        for r in self.list_labor_roles():
            ws4.append(
                [
                    r["correlativo"],
                    r["departamento"],
                    r["salario"],
                    r["empleados"],
                    r["horas_dia"],
                    r["horas_mensuales_netas"],
                    r["factor_prestacional"],
                    r["valor_hora_sin_factor"],
                    r["valor_hora_con_factor"],
                ]
            )

        # 5. COSTOS_FIJOS
        ws5 = wb.create_sheet("COSTOS_FIJOS")
        h5 = ["ID", "Tipo", "Concepto", "Importe", "Frecuencia", "Promedio Mensual"]
        ws5.append(h5)
        style_header(ws5, 1, len(h5))
        for fc in self.list_fixed_costs():
            ws5.append([fc["correlativo"], fc["tipo"], fc["concepto"], fc["importe"], fc["frecuencia"], fc["promedio_mensual"]])

        # 6. LIBRO_COMPRAS
        ws6 = wb.create_sheet("LIBRO_COMPRAS")
        h6 = ["ID", "Fecha", "Tipo Mov", "Categoria", "Insumo", "Proveedor", "Doc", "Cantidad", "Compras", "Fletes", "Total", "Medio Pago"]
        ws6.append(h6)
        style_header(ws6, 1, len(h6))
        for mv in self.list_inventory_movements():
            ws6.append([
                mv["id"], mv["fecha"], mv["mov_type"], mv["category"], mv["supply_name"],
                mv["proveedor"], mv["documento"], mv["cantidad"], mv["compras"], mv["fletes"],
                mv["compras"] + mv["fletes"], mv["medio_pago"],
            ])

        # 7. KARDEX_RESUMEN
        ksum = self.get_kardex_summary()
        ws7 = wb.create_sheet("KARDEX_RESUMEN")
        h7 = ["Insumo", "Categoria", "Unidad", "Stock Actual", "CPP Vigente", "Valor Inventario", "Total Comprado ($)", "Total Consumido ($)"]
        ws7.append(h7)
        style_header(ws7, 1, len(h7))
        for row in ksum["summary_rows"]:
            ws7.append([
                row["supply_name"], row["category"], row["unidad_medida"], row["stock_actual"],
                row["cpp_actual"], row["valor_inventario"], row["total_comprado"], row["total_consumido"],
            ])

        # 8. VENTAS_POS
        ws8 = wb.create_sheet("VENTAS_POS")
        h8 = ["ID", "Fecha", "Cliente", "Medio Pago", "Producto", "Categoria", "Cantidad", "Precio Unit.", "Descuento", "Venta Neta"]
        ws8.append(h8)
        style_header(ws8, 1, len(h8))
        for sl in self.list_sales():
            ws8.append([
                sl["id"], sl["fecha"], sl["cliente"], sl["medio_pago"], sl["product_name"],
                sl["categoria"], sl["cantidad"], sl["precio_unitario"], sl["descuento"], sl["ventas_netas"],
            ])

        # 9. ESTADOS_FINANCIEROS
        fs = self.get_financial_statements()
        ws9 = wb.create_sheet("ESTADOS_FINANCIEROS")
        ws9.append(["ESTADO / CONCEPTO", "IMPORTE ($)"])
        style_header(ws9, 1, 2)
        er = fs["income_statement"]
        cf_s = fs["cash_flow"]
        bs = fs["balance_sheet"]
        for k, v in [
            ("P&L - Ventas Netas", er["ventas_netas"]),
            ("P&L - Costo de Ventas (Kardex)", -er["costo_ventas"]),
            ("P&L - Utilidad Bruta", er["utilidad_bruta"]),
            ("P&L - Costos Fijos Operativos", -er["gastos_fijos"]),
            ("P&L - EBITDA", er["ebitda"]),
            ("P&L - Depreciacion", -er["depreciacion"]),
            ("P&L - Utilidad Neta", er["utilidad_neta"]),
            ("FLUJO - Saldo Inicial Efectivo", cf_s["saldo_inicial_efectivo"]),
            ("FLUJO - Entradas Efectivo/Banco", cf_s["entradas_totales"]),
            ("FLUJO - Salidas Compras + Gastos", -cf_s["salidas_totales"]),
            ("FLUJO - Saldo Final Efectivo", cf_s["saldo_final_efectivo"]),
            ("BALANCE - Activos Totales", bs["activos_totales"]),
            ("BALANCE - Pasivos Totales", bs["pasivos_totales"]),
            ("BALANCE - Patrimonio Total", bs["patrimonio_total"]),
            ("BALANCE - SUMAS IGUALES", bs["sumas_iguales"]),
        ]:
            ws9.append([k, v])

        wb.save(dest)
        return dest

    # ------------------------------------------------------------------ Kardex & Purchases
    def list_inventory_movements(self, mov_type: str | None = None) -> list[dict[str, Any]]:
        with self._conn() as con:
            if mov_type:
                rows = con.execute(
                    "SELECT * FROM inventory_movements WHERE mov_type = ? ORDER BY fecha DESC, id DESC",
                    (mov_type.upper(),),
                ).fetchall()
            else:
                rows = con.execute(
                    "SELECT * FROM inventory_movements ORDER BY fecha DESC, id DESC"
                ).fetchall()
        return [dict(r) for r in rows]

    def record_purchase(
        self,
        fecha: str,
        supply_name: str,
        category: str,
        proveedor: str,
        cantidad: float,
        compras: float,
        fletes: float,
        medio_pago: str,
        unidad_medida: str,
        documento: str = "",
        nota: str = "",
    ) -> int:
        if cantidad <= 0:
            raise ValueError("La cantidad comprada debe ser mayor que cero.")
        with self._conn() as con:
            cur = con.execute(
                """
                INSERT INTO inventory_movements
                (fecha, mov_type, supply_name, category, proveedor, documento, cantidad, compras, fletes, medio_pago, unidad_medida, sign, nota)
                VALUES (?, 'ENT', ?, ?, ?, ?, ?, ?, ?, ?, ?, 1.0, ?)
                """,
                (
                    fecha.strip(),
                    supply_name.strip(),
                    category.strip().upper(),
                    proveedor.strip() or "General",
                    documento.strip() or "COMPRA",
                    float(cantidad),
                    float(compras),
                    float(fletes),
                    medio_pago.strip().lower(),
                    unidad_medida.strip() or "Unidad",
                    nota.strip(),
                ),
            )
            return int(cur.lastrowid)

    def record_inventory_adjustment(
        self,
        fecha: str,
        supply_name: str,
        category: str,
        mov_type: str,
        cantidad: float,
        unit_cost: float,
        unidad_medida: str,
        nota: str = "",
    ) -> int:
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        mtype = mov_type.upper()
        sign = 1.0 if mtype == "ENT" else -1.0
        compras = float(cantidad) * float(unit_cost) if mtype == "ENT" else 0.0
        with self._conn() as con:
            cur = con.execute(
                """
                INSERT INTO inventory_movements
                (fecha, mov_type, supply_name, category, proveedor, documento, cantidad, compras, fletes, medio_pago, unidad_medida, sign, nota)
                VALUES (?, ?, ?, ?, 'Ajuste Manual', 'AJUSTE', ?, ?, 0.0, 'ajuste', ?, ?, ?)
                """,
                (
                    fecha.strip(),
                    "SAL" if mtype == "SAL" else "ENT",
                    supply_name.strip(),
                    category.strip().upper(),
                    float(cantidad),
                    compras,
                    unidad_medida.strip() or "Unidad",
                    sign,
                    nota.strip(),
                ),
            )
            return int(cur.lastrowid)

    def delete_inventory_movement(self, mov_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM inventory_movements WHERE id = ?", (mov_id,))

    def get_kardex_summary(self) -> dict[str, Any]:
        return summarize_inventory_and_purchases(self.list_supplies(), self.list_inventory_movements())

    def get_supply_kardex(self, supply_name: str) -> dict[str, Any]:
        return compute_kardex_for_supply(supply_name, self.list_inventory_movements())

    def sync_supplies_from_kardex_cpp(self) -> int:
        ksum = self.get_kardex_summary()
        updated = 0
        with self._conn() as con:
            for row in ksum["summary_rows"]:
                cpp = float(row["cpp_actual"])
                if cpp > 0:
                    sup = con.execute(
                        "SELECT id, margen_error FROM supplies WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))",
                        (row["supply_name"],),
                    ).fetchone()
                    if sup:
                        con.execute(
                            "UPDATE supplies SET precio_lote = ?, unidades_lote = 1.0 WHERE id = ?",
                            (cpp, sup["id"]),
                        )
                        updated += 1
        return updated

    # ------------------------------------------------------------------ Sales & Accounting Ledger
    def list_sales(self) -> list[dict[str, Any]]:
        with self._conn() as con:
            rows = con.execute("SELECT * FROM sales_entries ORDER BY fecha DESC, id DESC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["ventas_brutas"] = float(d["cantidad"]) * float(d["precio_unitario"])
            d["ventas_netas"] = max(0.0, d["ventas_brutas"] - float(d["descuento"]))
            out.append(d)
        return out

    def record_sale(
        self,
        fecha: str,
        cliente: str,
        medio_pago: str,
        product_id: int,
        cantidad: float,
        precio_unitario: float,
        descuento: float = 0.0,
        auto_deduct_kardex: bool = True,
    ) -> int:
        if cantidad <= 0:
            raise ValueError("La cantidad vendida debe ser mayor que cero.")
        prod = self.get_product(product_id)
        if not prod:
            raise ValueError("Producto no encontrado.")
        ksum_before = self.get_kardex_summary()
        costo_kardex_est = 0.0
        if auto_deduct_kardex:
            for it in prod["items"]:
                if it["element_type"] in ("ING", "EMQ", "BD"):
                    k = ksum_before["by_supply"].get(it["item_name"], {})
                    need = float(it["quantity"]) * float(cantidad)
                    avail = float(k.get("stock_actual", 0.0))
                    cpp = float(k.get("cpp_actual", 0.0))
                    costo_kardex_est += min(need, avail) * cpp

        with self._conn() as con:
            cur = con.execute(
                """
                INSERT INTO sales_entries
                (fecha, cliente, medio_pago, product_id, product_name, categoria, cantidad, precio_unitario, descuento, costo_unitario, costo_kardex)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fecha.strip(),
                    cliente.strip() or "Mostrador",
                    medio_pago.strip().lower(),
                    prod["id"],
                    prod["name"],
                    prod["category"],
                    float(cantidad),
                    float(precio_unitario),
                    float(descuento),
                    float(prod["cpt"]),
                    costo_kardex_est,
                ),
            )
            sid = int(cur.lastrowid)
            if auto_deduct_kardex:
                for it in prod["items"]:
                    if it["element_type"] in ("ING", "EMQ", "BD"):
                        con.execute(
                            """
                            INSERT INTO inventory_movements
                            (fecha, mov_type, supply_name, category, proveedor, documento, cantidad, compras, fletes, medio_pago, unidad_medida, sale_id, sign, nota)
                            VALUES (?, 'SAL', ?, ?, 'Consumo POS', ?, ?, 0.0, 0.0, ?, ?, ?, -1.0, ?)
                            """,
                            (
                                fecha.strip(),
                                it["item_name"],
                                it["element_type"],
                                f"VTA-{sid:04d}",
                                float(it["quantity"]) * float(cantidad),
                                medio_pago.strip().lower(),
                                it["unit_label"],
                                sid,
                                prod["name"],
                            ),
                        )
            return sid

    def delete_sale(self, sale_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM inventory_movements WHERE sale_id = ?", (sale_id,))
            con.execute("DELETE FROM sales_entries WHERE id = ?", (sale_id,))

    def list_fixed_cost_payments(self) -> list[dict[str, Any]]:
        with self._conn() as con:
            rows = con.execute("SELECT * FROM fixed_cost_payments ORDER BY fecha DESC, id DESC").fetchall()
        return [dict(r) for r in rows]

    def record_fixed_cost_payment(
        self,
        fecha: str,
        tipo: str,
        concepto: str,
        importe: float,
        medio_pago: str = "banco",
        estado: str = "Pagado",
        nota: str = "",
    ) -> int:
        if importe <= 0:
            raise ValueError("El importe debe ser mayor que cero.")
        with self._conn() as con:
            cur = con.execute(
                """
                INSERT INTO fixed_cost_payments (fecha, tipo, concepto, importe, medio_pago, estado, nota)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (fecha.strip(), tipo.strip(), concepto.strip(), float(importe), medio_pago.strip().lower(), estado.strip(), nota.strip()),
            )
            return int(cur.lastrowid)

    def delete_fixed_cost_payment(self, pay_id: int) -> None:
        with self._conn() as con:
            con.execute("DELETE FROM fixed_cost_payments WHERE id = ?", (pay_id,))

    def get_accounting_config(self) -> dict[str, float]:
        with self._conn() as con:
            row = con.execute("SELECT * FROM accounting_config WHERE id = 1").fetchone()
            return {k: float(row[k]) for k in row.keys() if k != "id"}

    def update_accounting_config(self, **kwargs: float) -> None:
        cur = self.get_accounting_config()
        cur.update({k: float(v) for k, v in kwargs.items() if k in cur})
        with self._conn() as con:
            con.execute(
                """
                UPDATE accounting_config
                SET caja_inicial = ?, banco_inicial = ?, equipos_bruto = ?, depreciacion_acum_inicial = ?,
                    depreciacion_periodo = ?, obligaciones_financieras = ?, tasa_impuestos = ?
                WHERE id = 1
                """,
                (
                    cur["caja_inicial"],
                    cur["banco_inicial"],
                    cur["equipos_bruto"],
                    cur["depreciacion_acum_inicial"],
                    cur["depreciacion_periodo"],
                    cur["obligaciones_financieras"],
                    cur["tasa_impuestos"],
                ),
            )

    def get_financial_statements(self, date_from: str | None = None, date_to: str | None = None) -> dict[str, Any]:
        return build_financial_statements(
            sales=self.list_sales(),
            fixed_payments=self.list_fixed_cost_payments(),
            inventory_movements=self.list_inventory_movements(),
            kardex_summary=self.get_kardex_summary(),
            accounting_cfg=self.get_accounting_config(),
            date_from=date_from,
            date_to=date_to,
        )
