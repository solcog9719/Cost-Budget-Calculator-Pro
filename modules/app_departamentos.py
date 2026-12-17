# -*- coding: utf-8 -*-
"""Módulo 2 UI: Prorrateo de Costos por Departamentos (Secciones Homogéneas)."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.departamentos import (
    default_bicicletas_case,
    export_departamentos_excel,
    solve_departamentos,
)
from ui_theme import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    CARD_HI,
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
    make_figure,
    make_kpi_card,
    parse_float,
    style_mpl_ax,
)


class DepartamentosApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ERP Costos · Prorrateo por Departamentos (Secciones Homogéneas)")
        self.geometry("1340x820")
        self.minsize(1120, 700)
        self.configure(bg=BG)
        apply_dark_ttk_style(self)

        self.data: dict[str, Any] = default_bicicletas_case()
        self.res: dict[str, Any] = solve_departamentos(self.data)

        self.moneda_var = tk.StringVar(value=self.data.get("moneda", "$"))
        self.metodo_pt_var = tk.StringVar(value=self.data.get("metodo_pt", "PROMEDIO"))

        self.kpi_primario = tk.StringVar()
        self.kpi_fab = tk.StringVar()
        self.kpi_prod = tk.StringVar()
        self.kpi_res = tk.StringVar()

        self._build_ui()
        self.recalculate()

    def _build_ui(self) -> None:
        # Header
        hdr = tk.Frame(self, bg=PANEL, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", padx=18, pady=10)
        tk.Label(left, text="Prorrateo de Costos por Departamentos", bg=PANEL, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(left, text="Reparto Primario · Subreparto Auxiliar · Aprovisionamiento · Producción y PyG Funcional", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right", padx=18)
        tk.Label(right, text="Val. PT:", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        cb_pt = ttk.Combobox(right, textvariable=self.metodo_pt_var, values=["PROMEDIO", "PEPS"], width=11, state="readonly")
        cb_pt.pack(side="left", padx=(0, 10))
        cb_pt.bind("<<ComboboxSelected>>", lambda _e: self.recalculate())

        ttk.Button(right, text="Cargar Caso Bicicletas", style="Secondary.TButton", command=self._reset_case).pack(side="left", padx=4)
        ttk.Button(right, text="Recalcular", style="Accent.TButton", command=self.recalculate).pack(side="left", padx=4)
        ttk.Button(right, text="Exportar Excel", style="Success.TButton", command=self._export_excel).pack(side="left", padx=4)

        # KPI Strip
        kpis = tk.Frame(self, bg=BG)
        kpis.pack(fill="x", padx=16, pady=(10, 6))
        for i in range(4):
            kpis.columnconfigure(i, weight=1, uniform="kpi")
        make_kpi_card(kpis, "Total Costes Primarios", self.kpi_primario, accent=CYAN).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        make_kpi_card(kpis, "Centro Fabricación (Tras Subreparto)", self.kpi_fab, accent=ACCENT).grid(row=0, column=1, sticky="nsew", padx=6)
        make_kpi_card(kpis, "Coste Total Producción", self.kpi_prod, accent=PURPLE).grid(row=0, column=2, sticky="nsew", padx=6)
        make_kpi_card(kpis, "Resultado de Explotación", self.kpi_res, accent=OK).grid(row=0, column=3, sticky="nsew", padx=(6, 0))

        # Notebook
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self.tab_reparto = ttk.Frame(self.nb)
        self.tab_prod = ttk.Frame(self.nb)
        self.tab_pyg = ttk.Frame(self.nb)

        self.nb.add(self.tab_reparto, text="  1. Reparto Primario & Subreparto  ")
        self.nb.add(self.tab_prod, text="  2. Compras, Kardex MP & Producción (+WIP)  ")
        self.nb.add(self.tab_pyg, text="  3. Cuenta de Resultados y Gráficos  ")

        self._build_tab_reparto()
        self._build_tab_prod()
        self._build_tab_pyg()

    # ------------------------------------------------------------------ Tab 1
    def _build_tab_reparto(self) -> None:
        top = tk.Frame(self.tab_reparto, bg=BG)
        top.pack(fill="both", expand=True, padx=8, pady=8)

        # Panel izquierdo: Editor de concepto primario
        left = tk.Frame(top, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=360)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)

        tk.Label(left, text="Editar Coste Primario", bg=CARD, fg=CYAN, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        tk.Label(left, text="Selecciona una fila de la tabla derecha para modificarla o agrega un nuevo concepto.", bg=CARD, fg=MUTED, font=("Segoe UI", 8), wraplength=330, justify="left").pack(anchor="w", padx=12, pady=(0, 8))

        self.prim_entries: dict[str, tk.Entry] = {}
        form = tk.Frame(left, bg=CARD)
        form.pack(fill="x", padx=12)
        for field in ["concepto"] + self.data["centros"]:
            row_f = tk.Frame(form, bg=CARD)
            row_f.pack(fill="x", pady=3)
            tk.Label(row_f, text=field, bg=CARD, fg=TEXT, width=20, anchor="w", font=("Segoe UI", 9)).pack(side="left")
            ent = tk.Entry(row_f, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
            ent.pack(side="right", fill="x", expand=True)
            self.prim_entries[field] = ent

        btns = tk.Frame(left, bg=CARD)
        btns.pack(fill="x", padx=12, pady=10)
        ttk.Button(btns, text="Guardar / Agregar Fila", style="Accent.TButton", command=self._save_primario_row).pack(fill="x", pady=2)
        ttk.Button(btns, text="Eliminar Fila Seleccionada", style="Secondary.TButton", command=self._del_primario_row).pack(fill="x", pady=2)

        # Drivers auxiliares editor
        tk.Label(left, text="Unidades de Obra Subreparto Auxiliar", bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        self.aux_sel_var = tk.StringVar(value=self.data["auxiliares"][0])
        cb_aux = ttk.Combobox(left, textvariable=self.aux_sel_var, values=self.data["auxiliares"], state="readonly")
        cb_aux.pack(fill="x", padx=12, pady=(0, 6))
        cb_aux.bind("<<ComboboxSelected>>", lambda _e: self._load_aux_driver_fields())

        self.aux_driver_frame = tk.Frame(left, bg=CARD)
        self.aux_driver_frame.pack(fill="x", padx=12)
        self.aux_entries: dict[str, tk.Entry] = {}
        self._build_aux_driver_fields()
        ttk.Button(left, text="Aplicar Reparto Auxiliar", style="Success.TButton", command=self._save_aux_drivers).pack(fill="x", padx=12, pady=8)

        # Panel derecho: Tablas de Reparto Primario y Subreparto
        right = tk.Frame(top, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        tk.Label(right, text="a) Cuadro de Reparto de Costes Indirectos (Primarios)", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        cols = ["concepto"] + self.data["centros"] + ["Total"]
        self.tree_prim = ttk.Treeview(right, columns=cols, show="headings", height=9)
        for c in cols:
            self.tree_prim.heading(c, text=c if c != "concepto" else "Concepto")
            self.tree_prim.column(c, width=130 if c != "concepto" else 170, anchor="w" if c == "concepto" else "e")
        self.tree_prim.pack(fill="both", expand=True)
        self.tree_prim.bind("<<TreeviewSelect>>", self._on_select_primario)

        tk.Label(right, text="b) Subreparto de Centros Auxiliares a Principales", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 4))
        self.tree_sub = ttk.Treeview(right, columns=cols, show="headings", height=6)
        for c in cols:
            self.tree_sub.heading(c, text=c if c != "concepto" else "Concepto")
            self.tree_sub.column(c, width=130 if c != "concepto" else 170, anchor="w" if c == "concepto" else "e")
        self.tree_sub.pack(fill="both", expand=True)

    def _build_aux_driver_fields(self) -> None:
        for w in self.aux_driver_frame.winfo_children():
            w.destroy()
        self.aux_entries.clear()
        for c in self.data["centros"]:
            rf = tk.Frame(self.aux_driver_frame, bg=CARD)
            rf.pack(fill="x", pady=2)
            tk.Label(rf, text=c, bg=CARD, fg=MUTED, width=20, anchor="w", font=("Segoe UI", 8)).pack(side="left")
            e = tk.Entry(rf, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
            e.pack(side="right", fill="x", expand=True)
            self.aux_entries[c] = e
        self._load_aux_driver_fields()

    def _load_aux_driver_fields(self) -> None:
        aux = self.aux_sel_var.get()
        rep = self.data["drivers_auxiliares"].get(aux, {}).get("reparto", {})
        for c, ent in self.aux_entries.items():
            ent.delete(0, tk.END)
            if c == aux:
                ent.insert(0, "0")
                ent.configure(state="disabled")
            else:
                ent.configure(state="normal")
                ent.insert(0, str(rep.get(c, 0.0)))

    def _save_aux_drivers(self) -> None:
        aux = self.aux_sel_var.get()
        rep = {}
        for c, ent in self.aux_entries.items():
            if c != aux:
                rep[c] = parse_float(ent.get(), 0.0)
        self.data["drivers_auxiliares"].setdefault(aux, {"unidad_obra": "Base", "reparto": {}})["reparto"] = rep
        self.recalculate()

    def _on_select_primario(self, _e=None) -> None:
        sel = self.tree_prim.selection()
        if not sel:
            return
        idx = self.tree_prim.index(sel[0])
        if idx >= len(self.data["costes_primarios"]):
            return
        row = self.data["costes_primarios"][idx]
        for k, ent in self.prim_entries.items():
            ent.delete(0, tk.END)
            ent.insert(0, str(row.get(k, "")))

    def _save_primario_row(self) -> None:
        concepto = self.prim_entries["concepto"].get().strip()
        if not concepto:
            messagebox.showwarning("Dato faltante", "Ingresa el nombre del concepto.")
            return
        new_row: dict[str, Any] = {"concepto": concepto}
        for c in self.data["centros"]:
            new_row[c] = parse_float(self.prim_entries[c].get(), 0.0)
        sel = self.tree_prim.selection()
        if sel and self.tree_prim.index(sel[0]) < len(self.data["costes_primarios"]):
            idx = self.tree_prim.index(sel[0])
            self.data["costes_primarios"][idx] = new_row
        else:
            self.data["costes_primarios"].append(new_row)
        self.recalculate()

    def _del_primario_row(self) -> None:
        sel = self.tree_prim.selection()
        if not sel:
            return
        idx = self.tree_prim.index(sel[0])
        if idx < len(self.data["costes_primarios"]):
            del self.data["costes_primarios"][idx]
            self.recalculate()

    # ------------------------------------------------------------------ Tab 2
    def _build_tab_prod(self) -> None:
        wrap = tk.Frame(self.tab_prod, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        # Panel edición rápida de producto + WIP
        ed = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        ed.pack(fill="x", pady=(0, 8))
        tk.Label(ed, text="Parámetros de Producto Seleccionado & Escenario WIP", bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=8, sticky="w", padx=10, pady=(8, 4))

        self.prod_vars = {
            "nombre": tk.StringVar(),
            "uds_producidas": tk.StringVar(),
            "mod_total": tk.StringVar(),
            "ratio_fab": tk.StringVar(),
            "uds_vendidas": tk.StringVar(),
            "precio_venta": tk.StringVar(),
            "wip_uds": tk.StringVar(),
        }
        labels = [
            ("Producto:", "nombre", 22),
            ("Uds Prod.:", "uds_producidas", 11),
            ("MOD Total:", "mod_total", 14),
            ("Ratio Fab (0-1):", "ratio_fab", 10),
            ("Uds Vend.:", "uds_vendidas", 11),
            ("Precio Vta:", "precio_venta", 10),
            ("WIP Uds:", "wip_uds", 10),
        ]
        for idx, (lbl, key, w) in enumerate(labels):
            tk.Label(ed, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).grid(row=1, column=idx * 2, sticky="e", padx=(8, 2), pady=6)
            ttk.Entry(ed, textvariable=self.prod_vars[key], width=w).grid(row=1, column=idx * 2 + 1, sticky="w", padx=(0, 6), pady=6)
        ttk.Button(ed, text="Actualizar Producto", style="Accent.TButton", command=self._save_product_edit).grid(row=1, column=14, padx=10, pady=6)

        tk.Label(wrap, text="c) Coste de Compras e Inventario de Materias Primas (con Aprovisionamiento)", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_mp = ["nombre", "ei_tot", "compras_uds", "compras_directo", "aprovisionamiento", "compras_total", "compras_cu", "consumo_uds", "consumo_tot", "ef_uds", "ef_tot"]
        self.tree_mp = ttk.Treeview(wrap, columns=cols_mp, show="headings", height=4)
        for c, t in zip(cols_mp, ["Material", "EI Total", "Compras Uds", "Compra Directa", "Aprov.", "Total Compra", "CU Compra", "Consumo Uds", "Consumo Total", "EF Uds", "EF Total"]):
            self.tree_mp.heading(c, text=t)
            self.tree_mp.column(c, width=105 if c != "nombre" else 160, anchor="w" if c == "nombre" else "e")
        self.tree_mp.pack(fill="x", pady=(4, 8))

        tk.Label(wrap, text="d-e) Coste de Producción por Producto e Inventario de Productos Terminados", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_pr = ["nombre", "uds_prod", "mp", "mod", "ggf", "total", "cu", "uds_vend", "cpv", "ef_uds", "ef_tot"]
        self.tree_prod = ttk.Treeview(wrap, columns=cols_pr, show="headings", height=5)
        for c, t in zip(cols_pr, ["Producto", "Uds Prod.", "MP Consumida", "MOD", "GGF", "Coste Prod.", "CU Prod.", "Uds Vend.", "CPV", "EF PT Uds", "EF PT Total"]):
            self.tree_prod.heading(c, text=t)
            self.tree_prod.column(c, width=105 if c != "nombre" else 170, anchor="w" if c == "nombre" else "e")
        self.tree_prod.pack(fill="x", pady=(4, 8))
        self.tree_prod.bind("<<TreeviewSelect>>", self._on_select_product)

        tk.Label(wrap, text="g) Supuesto Unidades en Curso (WIP — Producción Equivalente)", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        cols_w = ["prod", "term", "wip", "ue_mp", "ue_mod", "cu_term", "cu_wip", "val_term", "val_wip", "total"]
        self.tree_wip = ttk.Treeview(wrap, columns=cols_w, show="headings", height=4)
        for c, t in zip(cols_w, ["Producto", "Uds Term.", "Uds en Curso", "UE MP", "UE MOD/GGF", "CU Term.", "CU En Curso", "Valor Term.", "Valor En Curso", "Total"]):
            self.tree_wip.heading(c, text=t)
            self.tree_wip.column(c, width=110 if c != "prod" else 160, anchor="w" if c == "prod" else "e")
        self.tree_wip.pack(fill="both", expand=True, pady=(4, 0))

    def _on_select_product(self, _e=None) -> None:
        sel = self.tree_prod.selection()
        if not sel:
            return
        idx = self.tree_prod.index(sel[0])
        if idx >= len(self.data["productos"]):
            return
        p = self.data["productos"][idx]
        self.prod_vars["nombre"].set(str(p.get("nombre", "")))
        self.prod_vars["uds_producidas"].set(str(p.get("uds_producidas", 0)))
        self.prod_vars["mod_total"].set(str(p.get("mod_total", 0)))
        self.prod_vars["ratio_fab"].set(str(p.get("ratio_fab", 0)))
        self.prod_vars["uds_vendidas"].set(str(p.get("uds_vendidas", 0)))
        self.prod_vars["precio_venta"].set(str(p.get("precio_venta", 0)))
        self.prod_vars["wip_uds"].set(str(p.get("wip_uds", 0)))

    def _save_product_edit(self) -> None:
        sel = self.tree_prod.selection()
        idx = self.tree_prod.index(sel[0]) if sel else 0
        if idx >= len(self.data["productos"]):
            return
        p = self.data["productos"][idx]
        p["uds_producidas"] = parse_float(self.prod_vars["uds_producidas"].get(), p["uds_producidas"])
        p["mod_total"] = parse_float(self.prod_vars["mod_total"].get(), p["mod_total"])
        p["ratio_fab"] = parse_float(self.prod_vars["ratio_fab"].get(), p["ratio_fab"])
        p["uds_vendidas"] = parse_float(self.prod_vars["uds_vendidas"].get(), p["uds_vendidas"])
        p["precio_venta"] = parse_float(self.prod_vars["precio_venta"].get(), p["precio_venta"])
        w_u = parse_float(self.prod_vars["wip_uds"].get(), 0.0)
        p["wip_uds"] = w_u
        p["wip_activo"] = w_u > 0
        self.recalculate()

    # ------------------------------------------------------------------ Tab 3
    def _build_tab_pyg(self) -> None:
        wrap = tk.Frame(self.tab_pyg, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(wrap, bg=BG, width=480)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        tk.Label(left, text="f) Cuenta de Resultados Funcional", bg=BG, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.tree_pyg = ttk.Treeview(left, columns=["linea", "valor"], show="headings", height=14)
        self.tree_pyg.heading("linea", text="Concepto")
        self.tree_pyg.heading("valor", text="Importe Total")
        self.tree_pyg.column("linea", width=290, anchor="w")
        self.tree_pyg.column("valor", width=160, anchor="e")
        self.tree_pyg.pack(fill="both", expand=True)

        right = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)
        self.fig = make_figure((7.0, 4.8))
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

    # ------------------------------------------------------------------ Refresh
    def recalculate(self) -> None:
        self.data["metodo_pt"] = self.metodo_pt_var.get()
        self.res = solve_departamentos(self.data)
        sym = self.moneda_var.get()

        self.kpi_primario.set(fmt_money(self.res["total_costes_primarios"], sym, 0))
        self.kpi_fab.set(fmt_money(self.res["coste_fabricacion"], sym, 0))
        prod_tot = sum(p["coste_prod_total"] for p in self.res["productos"])
        self.kpi_prod.set(fmt_money(prod_tot, sym, 0))
        self.kpi_res.set(fmt_money(self.res["pyg"]["resultado_explotacion"], sym, 2))

        centros = self.res["centros"]
        for t in (self.tree_prim, self.tree_sub, self.tree_mp, self.tree_prod, self.tree_wip, self.tree_pyg):
            t.delete(*t.get_children())

        for f in self.res["filas_primario"]:
            self.tree_prim.insert("", "end", values=[f["concepto"]] + [fmt_money(f[c], sym, 0) for c in centros] + [fmt_money(f["Total"], sym, 0)])
        self.tree_prim.insert("", "end", values=["TOTAL COSTES PRIMARIOS"] + [fmt_money(self.res["primarios_tot"][c], sym, 0) for c in centros] + [fmt_money(self.res["total_costes_primarios"], sym, 0)])

        for s in self.res["subrepartos"]:
            self.tree_sub.insert("", "end", values=[s["concepto"]] + [fmt_money(s[c], sym, 0) for c in centros] + [fmt_money(s["Total"], sym, 0)])
        self.tree_sub.insert("", "end", values=["TOTAL TRAS SUBREPARTO"] + [fmt_money(self.res["totales_tras_subreparto"][c], sym, 0) for c in centros] + [fmt_money(sum(self.res["totales_tras_subreparto"].values()), sym, 0)])

        for m in self.res["kardex_mp"]:
            self.tree_mp.insert("", "end", values=[
                m["nombre"], fmt_money(m["ei_tot"], sym, 0), fmt_num(m["compras_uds"], 0),
                fmt_money(m["compras_directo"], sym, 0), fmt_money(m["aprovisionamiento"], sym, 0),
                fmt_money(m["compras_total"], sym, 0), fmt_money(m["compras_cu"], sym, 2),
                fmt_num(m["consumo_uds"], 0), fmt_money(m["consumo_tot"], sym, 0),
                fmt_num(m["ef_uds"], 0), fmt_money(m["ef_tot"], sym, 0),
            ])

        for p in self.res["productos"]:
            self.tree_prod.insert("", "end", values=[
                p["nombre"], fmt_num(p["uds_producidas"], 0), fmt_money(p["mp_total"], sym, 0),
                fmt_money(p["mod_total"], sym, 0), fmt_money(p["ggf_total"], sym, 0),
                fmt_money(p["coste_prod_total"], sym, 0), fmt_money(p["cu_prod"], sym, 2),
                fmt_num(p["uds_vendidas"], 0), fmt_money(p["cpv_tot"], sym, 0),
                fmt_num(p["ef_pt_uds"], 0), fmt_money(p["ef_pt_tot"], sym, 0),
            ])

        for w in self.res["escenario_wip"]:
            self.tree_wip.insert("", "end", values=[
                w["producto"], fmt_num(w["uds_terminadas"], 0), fmt_num(w["uds_wip"], 0),
                fmt_num(w["ue_mp"], 0), fmt_num(w["ue_mod"], 0),
                fmt_money(w["cu_terminada"], sym, 2), fmt_money(w["cu_wip"], sym, 2),
                fmt_money(w["val_terminadas"], sym, 0), fmt_money(w["val_wip"], sym, 0),
                fmt_money(w["total_prod"], sym, 0),
            ])

        pyg = self.res["pyg"]
        for lbl, val in [
            ("Ventas netas", pyg["ventas"]),
            ("(-) Coste de los productos vendidos (CPV)", -pyg["cpv"]),
            ("(=) Margen Bruto", pyg["margen_bruto"]),
            ("(-) Costes Comerciales / Distribución", -pyg["costes_comerciales"]),
            ("(=) Margen Comercial", pyg["margen_comercial"]),
            ("(-) Costes de Administración General", -pyg["costes_administracion"]),
            ("(=) RESULTADO DE EXPLOTACIÓN", pyg["resultado_explotacion"]),
        ]:
            self.tree_pyg.insert("", "end", values=[lbl, fmt_money(val, sym, 2)])

        self._draw_charts()

    def _draw_charts(self) -> None:
        self.fig.clear()
        ax1 = self.fig.add_subplot(121)
        ax2 = self.fig.add_subplot(122)

        centros = self.res["centros"]
        vals_prim = [self.res["primarios_tot"][c] / 1e6 for c in centros]
        vals_sub = [self.res["totales_tras_subreparto"][c] / 1e6 for c in centros]
        x = range(len(centros))
        ax1.bar([i - 0.18 for i in x], vals_prim, width=0.36, color=CYAN, label="Primarios")
        ax1.bar([i + 0.18 for i in x], vals_sub, width=0.36, color=OK, label="Tras Subreparto")
        ax1.set_xticks(list(x))
        ax1.set_xticklabels([c[:10] for c in centros], rotation=28, ha="right", fontsize=7)
        ax1.set_ylabel("Millones", fontsize=8)
        style_mpl_ax(ax1, "Reparto por Centros (M)")
        ax1.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        prods = self.res["productos"]
        names = [p["nombre"][:16] for p in prods]
        v_vta = [p["ventas"] / 1e6 for p in prods]
        v_cpv = [p["cpv_tot"] / 1e6 for p in prods]
        v_mb = [p["margen_bruto"] / 1e6 for p in prods]
        xp = range(len(prods))
        ax2.bar([i - 0.22 for i in xp], v_vta, width=0.22, color=ACCENT, label="Ventas")
        ax2.bar(list(xp), v_cpv, width=0.22, color=WARN, label="CPV")
        ax2.bar([i + 0.22 for i in xp], v_mb, width=0.22, color=OK, label="Margen Bruto")
        ax2.set_xticks(list(xp))
        ax2.set_xticklabels(names, rotation=15, ha="right", fontsize=8)
        ax2.set_ylabel("Millones", fontsize=8)
        style_mpl_ax(ax2, "Desempeño por Producto (M)")
        ax2.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        self.fig.tight_layout(pad=1.6)
        self.canvas.draw_idle()

    def _reset_case(self) -> None:
        self.data = default_bicicletas_case()
        self.metodo_pt_var.set(self.data["metodo_pt"])
        self._load_aux_driver_fields()
        self.recalculate()

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="reporte_departamentos_erp.xlsx",
        )
        if not path:
            return
        export_departamentos_excel(self.res, Path(path))
        messagebox.showinfo("Exportado", f"Reporte guardado en:\n{path}")


if __name__ == "__main__":
    DepartamentosApp().mainloop()
