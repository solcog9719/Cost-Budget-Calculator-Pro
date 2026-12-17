# -*- coding: utf-8 -*-
"""Módulo 4 UI: Órdenes de Producción (OT) y Caso Integral."""

from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.ordenes_integral import (
    REGIMENES_LABORALES,
    default_blacky_browny_case,
    export_ordenes_excel,
    solve_ordenes_integral,
)
from ui_theme import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    CYAN,
    ERR,
    MUTED,
    OK,
    PANEL,
    PURPLE,
    TEXT,
    WARN,
    apply_dark_ttk_style,
    fmt_money,
    fmt_num,
    fmt_pct,
    make_figure,
    make_kpi_card,
    parse_float,
    style_mpl_ax,
)


class OrdenesIntegralApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ERP Costos · Órdenes de Producción (OT) & Caso Integral")
        self.geometry("1380x840")
        self.minsize(1160, 720)
        self.configure(bg=BG)
        apply_dark_ttk_style(self)

        self.data: dict[str, Any] = default_blacky_browny_case()
        self.res: dict[str, Any] = solve_ordenes_integral(self.data)

        self.regimen_var = tk.StringVar(value=self.data["regimen"])
        self.kardex_var = tk.StringVar(value=self.data["metodo_kardex"])
        self.moneda_var = tk.StringVar(value=self.data["moneda"])
        self.uds_prod_var = tk.StringVar(value=str(int(self.data["unidades_producidas"])))
        self.uds_vend_var = tk.StringVar(value=str(int(self.data["unidades_vendidas"])))
        self.precio_vta_var = tk.StringVar(value=str(self.data["precio_venta_unit"]))
        self.base_cif_var = tk.StringVar(value=self.data["base_cif_pred"])
        self.tasa_cif_var = tk.StringVar(value=str(self.data["tasa_cif_predeterminada"]))

        self.kpi_mpd = tk.StringVar()
        self.kpi_mod = tk.StringVar()
        self.kpi_cif = tk.StringVar()
        self.kpi_prod = tk.StringVar()
        self.kpi_cu = tk.StringVar()

        self._build_ui()
        self.recalculate()

    def _build_ui(self) -> None:
        hdr = tk.Frame(self, bg=PANEL, height=74)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", padx=16, pady=8)
        tk.Label(left, text="Órdenes de Producción (OT) & Caso Integral", bg=PANEL, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(left, text="Kardex MPD (Fletes/Dctos) · Planilla (COP/PEN) · Prorrateo Planta/Adm/Vtas · Hojas OT & Tasa CIF", bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")

        ctrl = tk.Frame(hdr, bg=PANEL)
        ctrl.pack(side="right", padx=14)
        for lbl, var, vals, w in [
            ("Régimen:", self.regimen_var, list(REGIMENES_LABORALES.keys()), 13),
            ("Kardex:", self.kardex_var, ["PROMEDIO", "PEPS"], 10),
            ("Moneda:", self.moneda_var, ["S/.", "$", "COP", "USD"], 6),
        ]:
            tk.Label(ctrl, text=lbl, bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(6, 2))
            cb = ttk.Combobox(ctrl, textvariable=var, values=vals, width=w, state="readonly")
            cb.pack(side="left", padx=2)
            cb.bind("<<ComboboxSelected>>", self._on_regime_or_kardex)

        ttk.Button(ctrl, text="Caso Blacky & Browny", style="Secondary.TButton", command=self._reset_case).pack(side="left", padx=(10, 4))
        ttk.Button(ctrl, text="Recalcular", style="Accent.TButton", command=self.recalculate).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Exportar Excel", style="Success.TButton", command=self._export_excel).pack(side="left", padx=4)

        # Barra de parámetros globales
        bar = tk.Frame(self, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        bar.pack(fill="x", padx=16, pady=(8, 4))
        for idx, (lbl, var, w) in enumerate([
            ("Uds Producidas:", self.uds_prod_var, 10),
            ("Uds Vendidas:", self.uds_vend_var, 10),
            ("Precio Venta u.:", self.precio_vta_var, 8),
            ("Base Tasa CIF (OT):", self.base_cif_var, 10),
            ("Tasa CIF Pred.:", self.tasa_cif_var, 8),
        ]):
            tk.Label(bar, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(10, 3), pady=6)
            if lbl == "Base Tasa CIF (OT):":
                ttk.Combobox(bar, textvariable=var, values=["MOD", "HORAS", "UNIDADES", "PRIMO"], width=w, state="readonly").pack(side="left", padx=(0, 6), pady=6)
            else:
                ttk.Entry(bar, textvariable=var, width=w).pack(side="left", padx=(0, 6), pady=6)
        ttk.Button(bar, text="Aplicar Parámetros", style="Secondary.TButton", command=self.recalculate).pack(side="right", padx=10, pady=5)

        # KPIs
        kpis = tk.Frame(self, bg=BG)
        kpis.pack(fill="x", padx=16, pady=(4, 6))
        for i in range(5):
            kpis.columnconfigure(i, weight=1, uniform="kpi")
        make_kpi_card(kpis, "Consumo MPD (Kardex)", self.kpi_mpd, accent=CYAN).grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        make_kpi_card(kpis, "MOD Total (+Cargas)", self.kpi_mod, accent=ACCENT).grid(row=0, column=1, sticky="nsew", padx=5)
        make_kpi_card(kpis, "CIF Real Total", self.kpi_cif, accent=WARN).grid(row=0, column=2, sticky="nsew", padx=5)
        make_kpi_card(kpis, "Costo de Producción", self.kpi_prod, accent=OK).grid(row=0, column=3, sticky="nsew", padx=5)
        make_kpi_card(kpis, "Costo Unitario Prod.", self.kpi_cu, accent=PURPLE).grid(row=0, column=4, sticky="nsew", padx=(5, 0))

        # Notebook
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=16, pady=(2, 14))
        self.tab_kardex = ttk.Frame(self.nb)
        self.tab_mo_cif = ttk.Frame(self.nb)
        self.tab_cierre = ttk.Frame(self.nb)

        self.nb.add(self.tab_kardex, text="  1. Kardex MPD (Fletes, Seguros y Descuentos)  ")
        self.nb.add(self.tab_mo_cif, text="  2. Planilla de Mano de Obra & Prorrateo CIF  ")
        self.nb.add(self.tab_cierre, text="  3. Hojas por Orden (OT), Estado de Costos y PyG  ")

        self._build_tab_kardex()
        self._build_tab_mo_cif()
        self._build_tab_cierre()

    # ------------------------------------------------------------------ Tab 1: Kardex
    def _build_tab_kardex(self) -> None:
        wrap = tk.Frame(self.tab_kardex, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        form = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        form.pack(fill="x", pady=(0, 8))
        tk.Label(form, text="Agregar Movimiento al Kardex MPD", bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=12, sticky="w", padx=10, pady=(8, 4))

        self.kx_vars = {
            "fecha": tk.StringVar(value="2021-06-29"),
            "tipo": tk.StringVar(value="SALIDA"),
            "detalle": tk.StringVar(value="Requisición adicional"),
            "cantidad": tk.StringVar(value="1000"),
            "cu_base": tk.StringVar(value="2.50"),
            "flete_unit": tk.StringVar(value="0.0"),
            "seguro_unit": tk.StringVar(value="0.0"),
            "descuento_pct": tk.StringVar(value="0.0"),
            "ot": tk.StringVar(value="OT-101"),
        }
        items = [
            ("Fecha:", "fecha", 11), ("Tipo:", "tipo", 10), ("Detalle:", "detalle", 20),
            ("Cant.:", "cantidad", 8), ("CU Base:", "cu_base", 7), ("Flete/u:", "flete_unit", 6),
            ("Seg/u:", "seguro_unit", 6), ("Dcto(0-1):", "descuento_pct", 6), ("OT:", "ot", 8),
        ]
        for idx, (lbl, k, w) in enumerate(items):
            tk.Label(form, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).grid(row=1, column=idx, sticky="w", padx=6)
            if k == "tipo":
                ttk.Combobox(form, textvariable=self.kx_vars[k], values=["COMPRA", "SALIDA"], width=w, state="readonly").grid(row=2, column=idx, padx=6, pady=(2, 8))
            else:
                ttk.Entry(form, textvariable=self.kx_vars[k], width=w).grid(row=2, column=idx, padx=6, pady=(2, 8))

        ttk.Button(form, text="+ Agregar", style="Accent.TButton", command=self._add_kardex_row).grid(row=2, column=9, padx=6, pady=(2, 8))
        ttk.Button(form, text="Eliminar Sel.", style="Secondary.TButton", command=self._del_kardex_row).grid(row=2, column=10, padx=6, pady=(2, 8))

        cols = ["fecha", "tipo", "detalle", "ot", "eq", "ecu", "etot", "sq", "scu", "stot", "fq", "fcu", "ftot"]
        hdrs = ["Fecha", "Tipo", "Detalle", "OT", "Ent. Cant", "Ent. CU", "Ent. Total", "Sal. Cant", "Sal. CU", "Sal. Total", "Saldo Cant", "Saldo CU", "Saldo Total"]
        self.tree_kx = ttk.Treeview(wrap, columns=cols, show="headings", height=16)
        for c, h in zip(cols, hdrs):
            self.tree_kx.heading(c, text=h)
            self.tree_kx.column(c, width=180 if c == "detalle" else 88, anchor="w" if c in ("fecha", "tipo", "detalle", "ot") else "e")
        self.tree_kx.pack(fill="both", expand=True)

    def _add_kardex_row(self) -> None:
        self.data["kardex_movimientos"].append({
            "fecha": self.kx_vars["fecha"].get().strip(),
            "tipo": self.kx_vars["tipo"].get().strip(),
            "detalle": self.kx_vars["detalle"].get().strip(),
            "cantidad": parse_float(self.kx_vars["cantidad"].get(), 0.0),
            "cu_base": parse_float(self.kx_vars["cu_base"].get(), 0.0),
            "flete_unit": parse_float(self.kx_vars["flete_unit"].get(), 0.0),
            "seguro_unit": parse_float(self.kx_vars["seguro_unit"].get(), 0.0),
            "descuento_pct": parse_float(self.kx_vars["descuento_pct"].get(), 0.0),
            "ot": self.kx_vars["ot"].get().strip() or "GENERAL",
        })
        self.recalculate()

    def _del_kardex_row(self) -> None:
        sel = self.tree_kx.selection()
        if not sel:
            return
        idx = self.tree_kx.index(sel[0])
        if 0 <= idx < len(self.data["kardex_movimientos"]):
            del self.data["kardex_movimientos"][idx]
            self.recalculate()

    # ------------------------------------------------------------------ Tab 2: MO & CIF
    def _build_tab_mo_cif(self) -> None:
        wrap = tk.Frame(self.tab_mo_cif, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        # Editor de con_hijos / sueldo para corregir rápidamente casos como el del Excel
        top_ed = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        top_ed.pack(fill="x", pady=(0, 8))
        tk.Label(top_ed, text="Ajuste Rápido Línea de Planilla Seleccionada (ej. # con hijos / Asignación Familiar)", bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(side="left", padx=10, pady=8)
        self.mo_hijos_var = tk.StringVar()
        self.mo_sueldo_var = tk.StringVar()
        self.mo_ot_var = tk.StringVar()
        tk.Label(top_ed, text="Con Hijos:", bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(10, 2))
        ttk.Entry(top_ed, textvariable=self.mo_hijos_var, width=6).pack(side="left", padx=2)
        tk.Label(top_ed, text="Sueldo/Jornal/Tarifa:", bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(10, 2))
        ttk.Entry(top_ed, textvariable=self.mo_sueldo_var, width=10).pack(side="left", padx=2)
        tk.Label(top_ed, text="OT:", bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(10, 2))
        ttk.Entry(top_ed, textvariable=self.mo_ot_var, width=9).pack(side="left", padx=2)
        ttk.Button(top_ed, text="Actualizar Línea", style="Accent.TButton", command=self._save_mo_line).pack(side="left", padx=10, pady=6)

        tk.Label(wrap, text="Planilla de Mano de Obra + Cargas Sociales", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_mo = ["concepto", "area", "mod", "ot", "base", "asig", "sub", "cargas", "tot"]
        self.tree_mo = ttk.Treeview(wrap, columns=cols_mo, show="headings", height=7)
        for c, h in zip(cols_mo, ["Concepto", "Área", "Modalidad", "OT", "Rem. Base", "Asig. Fam.", "Subtotal", "Cargas Soc.", "Total"]):
            self.tree_mo.heading(c, text=h)
            self.tree_mo.column(c, width=240 if c == "concepto" else 105, anchor="w" if c in ("concepto", "area", "mod", "ot") else "e")
        self.tree_mo.pack(fill="x", pady=(4, 8))
        self.tree_mo.bind("<<TreeviewSelect>>", self._on_select_mo)

        tk.Label(wrap, text="Prorrateo de Gastos Compartidos (Producción CIF vs. Administración vs. Ventas)", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_pr = ["concepto", "monto", "prod", "adm", "vtas"]
        self.tree_pror = ttk.Treeview(wrap, columns=cols_pr, show="headings", height=9)
        for c, h in zip(cols_pr, ["Concepto", "Monto Total", "Producción (CIF)", "G. Administración", "G. Ventas"]):
            self.tree_pror.heading(c, text=h)
            self.tree_pror.column(c, width=280 if c == "concepto" else 160, anchor="w" if c == "concepto" else "e")
        self.tree_pror.pack(fill="both", expand=True, pady=(4, 0))

    def _on_select_mo(self, _e=None) -> None:
        sel = self.tree_mo.selection()
        if not sel:
            return
        idx = self.tree_mo.index(sel[0])
        if idx >= len(self.data["planilla"]):
            return
        row = self.data["planilla"][idx]
        self.mo_hijos_var.set(str(row.get("con_hijos", 0)))
        if row["modalidad"] == "FIJO_JORNAL":
            self.mo_sueldo_var.set(str(row.get("jornal_diario", 0)))
        elif row["modalidad"] == "DESTAJO":
            self.mo_sueldo_var.set(str(row.get("destajo_tarifa", 0)))
        else:
            self.mo_sueldo_var.set(str(row.get("sueldo_total", 0)))
        self.mo_ot_var.set(str(row.get("ot", "GENERAL")))

    def _save_mo_line(self) -> None:
        sel = self.tree_mo.selection()
        if not sel:
            return
        idx = self.tree_mo.index(sel[0])
        if idx >= len(self.data["planilla"]):
            return
        row = self.data["planilla"][idx]
        row["con_hijos"] = parse_float(self.mo_hijos_var.get(), 0.0)
        val = parse_float(self.mo_sueldo_var.get(), 0.0)
        if row["modalidad"] == "FIJO_JORNAL":
            row["jornal_diario"] = val
        elif row["modalidad"] == "DESTAJO":
            row["destajo_tarifa"] = val
        else:
            row["sueldo_total"] = val
        row["ot"] = self.mo_ot_var.get().strip() or "GENERAL"
        self.recalculate()

    # ------------------------------------------------------------------ Tab 3: OT + Cierre + Chart
    def _build_tab_cierre(self) -> None:
        wrap = tk.Frame(self.tab_cierre, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        tk.Label(wrap, text="Hojas de Costo por Orden de Producción (OT) — Tasa CIF Predeterminada", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_ot = ["cod", "cli", "prod", "est", "uds", "mpd", "mod", "cif", "tot", "cu"]
        self.tree_ot = ttk.Treeview(wrap, columns=cols_ot, show="headings", height=4)
        for c, h in zip(cols_ot, ["Orden", "Cliente", "Producto", "Estado", "Uds", "MPD", "MOD", "CIF Aplicado", "Costo Total", "CU"]):
            self.tree_ot.heading(c, text=h)
            self.tree_ot.column(c, width=155 if c in ("cli", "prod", "est") else 95, anchor="w" if c in ("cod", "cli", "prod", "est") else "e")
        self.tree_ot.pack(fill="x", pady=(4, 4))

        self.lbl_cif_var = tk.Label(wrap, text="", bg=BG, fg=WARN, font=("Segoe UI", 9, "bold"))
        self.lbl_cif_var.pack(anchor="w", pady=(0, 8))

        bot = tk.Frame(wrap, bg=BG)
        bot.pack(fill="both", expand=True)

        left = tk.Frame(bot, bg=BG, width=540)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        tk.Label(left, text="Estado de Costos de Producción, Costo de Ventas y PyG", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.tree_est = ttk.Treeview(left, columns=["linea", "valor"], show="headings", height=16)
        self.tree_est.heading("linea", text="Concepto Contable")
        self.tree_est.heading("valor", text="Importe")
        self.tree_est.column("linea", width=360, anchor="w")
        self.tree_est.column("valor", width=160, anchor="e")
        self.tree_est.pack(fill="both", expand=True, pady=(4, 0))

        right = tk.Frame(bot, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)
        self.fig = make_figure((6.2, 4.2))
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

    # ------------------------------------------------------------------ Recalc
    def _on_regime_or_kardex(self, _e=None) -> None:
        reg = self.regimen_var.get()
        if reg in REGIMENES_LABORALES and _e is not None:
            # Si cambió el régimen, sugerir moneda asociada cuando corresponda
            if reg == "PERU":
                self.moneda_var.set("S/.")
            elif reg == "COLOMBIA":
                self.moneda_var.set("$")
        self.recalculate()

    def recalculate(self) -> None:
        self.data["regimen"] = self.regimen_var.get()
        self.data["metodo_kardex"] = self.kardex_var.get()
        self.data["moneda"] = self.moneda_var.get()
        self.data["unidades_producidas"] = parse_float(self.uds_prod_var.get(), 67_000.0)
        self.data["unidades_vendidas"] = parse_float(self.uds_vend_var.get(), 63_000.0)
        self.data["precio_venta_unit"] = parse_float(self.precio_vta_var.get(), 4.20)
        self.data["base_cif_pred"] = self.base_cif_var.get()
        self.data["tasa_cif_predeterminada"] = parse_float(self.tasa_cif_var.get(), 2.15)

        self.res = solve_ordenes_integral(self.data)
        sym = self.data["moneda"]
        ec = self.res["estado_costos"]

        self.kpi_mpd.set(fmt_money(ec["mpd"], sym, 2))
        self.kpi_mod.set(fmt_money(ec["mod"], sym, 2))
        self.kpi_cif.set(fmt_money(ec["cif_real"], sym, 2))
        self.kpi_prod.set(fmt_money(ec["costo_produccion"], sym, 2))
        self.kpi_cu.set(fmt_money(ec["costo_unitario"], sym, 2))

        for t in (self.tree_kx, self.tree_mo, self.tree_pror, self.tree_ot, self.tree_est):
            t.delete(*t.get_children())

        for f in self.res["kardex"]["filas"]:
            self.tree_kx.insert("", "end", values=[
                f["fecha"], f["tipo"], f["detalle"], f["ot"],
                fmt_num(f["ent_qty"], 0), fmt_money(f["ent_cu"], sym, 2), fmt_money(f["ent_tot"], sym, 2),
                fmt_num(f["sal_qty"], 0), fmt_money(f["sal_cu"], sym, 2), fmt_money(f["sal_tot"], sym, 2),
                fmt_num(f["saldo_qty"], 0), fmt_money(f["saldo_cu"], sym, 2), fmt_money(f["saldo_tot"], sym, 2),
            ])

        for r in self.res["planilla"]:
            self.tree_mo.insert("", "end", values=[
                r["concepto"], r["area"], r["modalidad"], r["ot"],
                fmt_money(r["rem_base"], sym, 2), fmt_money(r["asig_fam"], sym, 2),
                fmt_money(r["subtotal"], sym, 2), fmt_money(r["cargas"], sym, 2), fmt_money(r["total"], sym, 2),
            ])

        for g in self.res["prorrateos"]:
            self.tree_pror.insert("", "end", values=[
                g["concepto"], fmt_money(g["monto"], sym, 2),
                fmt_money(g["prod"], sym, 2), fmt_money(g["adm"], sym, 2), fmt_money(g["vtas"], sym, 2),
            ])

        for o in self.res["ordenes"]:
            self.tree_ot.insert("", "end", values=[
                o["codigo"], o["cliente"], o["producto"], o["estado"], fmt_num(o["unidades"], 0),
                fmt_money(o["mpd"], sym, 2), fmt_money(o["mod"], sym, 2),
                fmt_money(o["cif_aplicado"], sym, 2), fmt_money(o["costo_total"], sym, 2), fmt_money(o["costo_unitario"], sym, 2),
            ])

        v_cif = self.res["variacion_cif"]
        self.lbl_cif_var.configure(
            text=f"CIF Aplicado (OT): {fmt_money(self.res['cif_aplicado_total'], sym)}   |   CIF Real: {fmt_money(ec['cif_real'], sym)}   |   Variación: {fmt_money(v_cif, sym)} ({self.res['tipo_variacion_cif']})",
            fg=OK if abs(v_cif) < 500 else WARN,
        )

        pyg = self.res["pyg"]
        for lbl, val in [
            ("(+) Inventario Inicial PEP", ec["pep_inicial"]),
            ("(+) Consumo MPD (Kardex)", ec["mpd"]),
            ("(+) Mano de Obra Directa (MOD)", ec["mod"]),
            ("(+) Costos Indirectos Reales (CIF)", ec["cif_real"]),
            ("(-) Inventario Final PEP", -ec["pep_final"]),
            ("(=) COSTO DE PRODUCCIÓN TOTAL", ec["costo_produccion"]),
            (f"(-) Inv. Final PT ({fmt_num(ec['inv_final_pt_uds'], 0)} u)", -ec["inv_final_pt_val"]),
            ("(=) COSTO DE VENTAS", ec["costo_ventas"]),
            ("----------------------------------------", 0.0),
            (f"(+) Ventas Totales ({fmt_num(ec['unidades_vendidas'], 0)} u)", pyg["ventas"]),
            ("(=) Utilidad Bruta", pyg["utilidad_bruta"]),
            ("(-) Gastos Administración", -pyg["gastos_adm"]),
            ("(-) Gastos de Ventas", -pyg["gastos_vtas"]),
            ("(=) UTILIDAD OPERATIVA", pyg["utilidad_operativa"]),
        ]:
            self.tree_est.insert("", "end", values=[lbl, "" if lbl.startswith("---") else fmt_money(val, sym, 2)])

        self._draw_chart()

    def _draw_chart(self) -> None:
        self.fig.clear()
        ax1 = self.fig.add_subplot(121)
        ax2 = self.fig.add_subplot(122)

        ec = self.res["estado_costos"]
        elems = ["MPD", "MOD", "CIF Real"]
        vals = [ec["mpd"], ec["mod"], ec["cif_real"]]
        ax1.bar(elems, vals, color=[CYAN, ACCENT, WARN])
        style_mpl_ax(ax1, "Estructura Costo de Producción")

        ots = self.res["ordenes"]
        if ots:
            cods = [o["codigo"] for o in ots]
            m1 = [o["mpd"] for o in ots]
            m2 = [o["mod"] for o in ots]
            m3 = [o["cif_aplicado"] for o in ots]
            x = list(range(len(cods)))
            ax2.bar(x, m1, label="MPD", color=CYAN)
            ax2.bar(x, m2, bottom=m1, label="MOD", color=ACCENT)
            ax2.bar(x, m3, bottom=[a + b for a, b in zip(m1, m2)], label="CIF Apl.", color=PURPLE)
            ax2.set_xticks(x)
            ax2.set_xticklabels(cods)
            style_mpl_ax(ax2, "Costo Acumulado por Orden (OT)")
            ax2.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        self.fig.tight_layout(pad=1.5)
        self.canvas.draw_idle()

    def _reset_case(self) -> None:
        self.data = default_blacky_browny_case()
        self.regimen_var.set(self.data["regimen"])
        self.kardex_var.set(self.data["metodo_kardex"])
        self.moneda_var.set(self.data["moneda"])
        self.uds_prod_var.set(str(int(self.data["unidades_producidas"])))
        self.uds_vend_var.set(str(int(self.data["unidades_vendidas"])))
        self.precio_vta_var.set(str(self.data["precio_venta_unit"]))
        self.base_cif_var.set(self.data["base_cif_pred"])
        self.tasa_cif_var.set(str(self.data["tasa_cif_predeterminada"]))
        self.recalculate()

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="reporte_ordenes_integral.xlsx",
        )
        if not path:
            return
        export_ordenes_excel(self.res, Path(path))
        messagebox.showinfo("Exportado", f"Reporte guardado en:\n{path}")


if __name__ == "__main__":
    OrdenesIntegralApp().mainloop()
