# -*- coding: utf-8 -*-
"""Módulo 5 UI: Costos Estándar, Variaciones y Contabilización PUC (Guía UNAB)."""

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

from engines.estandar_puc import (
    default_compania_x_case,
    export_estandar_excel,
    solve_estandar_puc,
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


class EstandarPucApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ERP Costos · Costos Estándar, Variaciones y Contabilización PUC")
        self.geometry("1380x840")
        self.minsize(1160, 720)
        self.configure(bg=BG)
        apply_dark_ttk_style(self)

        self.data: dict[str, Any] = default_compania_x_case()
        self.res: dict[str, Any] = solve_estandar_puc(self.data)

        self.moneda_var = tk.StringVar(value=self.data.get("moneda", "$"))
        self.uds_var = tk.StringVar(value=str(int(self.data["unidades_producidas"])))
        self.cap_var = tk.StringVar(value=self.data["capacidad_tipo"])
        self.nop_var = tk.StringVar(value=str(self.data["nop"]))
        self.cifpf_var = tk.StringVar(value=str(self.data["cif_p_fijo"]))
        self.cifpv_var = tk.StringVar(value=str(self.data["cif_p_variable"]))
        self.cifr_var = tk.StringVar(value=str(self.data["cif_real_total"]))

        self.kpi_cu_std = tk.StringVar()
        self.kpi_var_mp = tk.StringVar()
        self.kpi_var_mod = tk.StringVar()
        self.kpi_var_cif = tk.StringVar()
        self.kpi_tst = tk.StringVar()

        self._build_ui()
        self.recalculate()

    def _build_ui(self) -> None:
        hdr = tk.Frame(self, bg=PANEL, height=70)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", padx=16, pady=8)
        tk.Label(left, text="Costos Estándar, Análisis de Variaciones y PUC", bg=PANEL, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(left, text="Guía UNAB · Kardex al Estándar vs. Real (1405 / 7105 / 2205) · MPD · MOD con Holgura · 3 Variaciones CIF", bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")

        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right", padx=14)
        ttk.Button(right, text="Caso Compañía X (UNAB)", style="Secondary.TButton", command=self._reset_case).pack(side="left", padx=4)
        ttk.Button(right, text="Recalcular", style="Accent.TButton", command=self.recalculate).pack(side="left", padx=4)
        ttk.Button(right, text="Exportar Excel", style="Success.TButton", command=self._export_excel).pack(side="left", padx=4)

        # Barra de parámetros globales + CIF
        bar = tk.Frame(self, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        bar.pack(fill="x", padx=16, pady=(8, 4))
        for lbl, var, w, is_cb, vals in [
            ("Unidades:", self.uds_var, 8, False, None),
            ("Capacidad:", self.cap_var, 10, True, ["MEDIA", "TEORICA"]),
            ("NOP (Hs MOD):", self.nop_var, 8, False, None),
            ("CIFP Fijo:", self.cifpf_var, 11, False, None),
            ("CIFP Variable:", self.cifpv_var, 11, False, None),
            ("CIF Real Total:", self.cifr_var, 11, False, None),
        ]:
            tk.Label(bar, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(10, 2), pady=6)
            if is_cb:
                ttk.Combobox(bar, textvariable=var, values=vals, width=w, state="readonly").pack(side="left", padx=(0, 6), pady=6)
            else:
                ttk.Entry(bar, textvariable=var, width=w).pack(side="left", padx=(0, 6), pady=6)
        ttk.Button(bar, text="Aplicar", style="Secondary.TButton", command=self.recalculate).pack(side="right", padx=10, pady=5)

        kpis = tk.Frame(self, bg=BG)
        kpis.pack(fill="x", padx=16, pady=(4, 6))
        for i in range(5):
            kpis.columnconfigure(i, weight=1, uniform="kpi")
        make_kpi_card(kpis, "Costo Estándar / Unidad", self.kpi_cu_std, accent=CYAN).grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        make_kpi_card(kpis, "Tasa CIF Total (TSt)", self.kpi_tst, accent=PURPLE).grid(row=0, column=1, sticky="nsew", padx=5)
        make_kpi_card(kpis, "Var. Neta MPD (P + Q)", self.kpi_var_mp, accent=ACCENT).grid(row=0, column=2, sticky="nsew", padx=5)
        make_kpi_card(kpis, "Var. Neta MOD (S + E)", self.kpi_var_mod, accent=OK).grid(row=0, column=3, sticky="nsew", padx=5)
        make_kpi_card(kpis, "Var. Neta CIF (3 Vías)", self.kpi_var_cif, accent=WARN).grid(row=0, column=4, sticky="nsew", padx=(5, 0))

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=16, pady=(2, 14))
        self.tab_mat = ttk.Frame(self.nb)
        self.tab_mod_cif = ttk.Frame(self.nb)
        self.tab_diag = ttk.Frame(self.nb)

        self.nb.add(self.tab_mat, text="  1. Materiales, Kardex Estándar vs. Real & Asientos PUC  ")
        self.nb.add(self.tab_mod_cif, text="  2. MOD (Holguras), Tasas CIF y 7 Variaciones  ")
        self.nb.add(self.tab_diag, text="  3. Diagnóstico de Causas (Guía UNAB) & Gráficos  ")

        self._build_tab_mat()
        self._build_tab_mod_cif()
        self._build_tab_diag()

    # ------------------------------------------------------------------ Tab 1
    def _build_tab_mat(self) -> None:
        wrap = tk.Frame(self.tab_mat, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        # Editor rápido de material seleccionado
        ed = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        ed.pack(fill="x", pady=(0, 6))
        tk.Label(ed, text="Editar Material Seleccionado:", bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(side="left", padx=10, pady=6)
        self.mat_vars = {k: tk.StringVar() for k in ("q_std_unit", "p_std", "q_comprada", "p_real_compra", "q_usada")}
        for lbl, k in [("Q Std/u:", "q_std_unit"), ("P Std:", "p_std"), ("Q Comp.:", "q_comprada"), ("P Real:", "p_real_compra"), ("Q Usada:", "q_usada")]:
            tk.Label(ed, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            ttk.Entry(ed, textvariable=self.mat_vars[k], width=9).pack(side="left", padx=2)
        ttk.Button(ed, text="Guardar Material", style="Accent.TButton", command=self._save_mat_edit).pack(side="left", padx=10, pady=5)

        cols_m = ["cod", "nom", "qsu", "ps", "qc", "pr", "inv_s", "prov_r", "vp", "qu", "qp", "vq"]
        hdrs_m = ["Cód.", "Material", "Q Std/u", "P Std", "Q Comp.", "P Real", "Inv. Estándar", "Prov. Real", "Var. Precio Compra", "Q Usada", "Q Permitida", "Var. Cantidad"]
        self.tree_mats = ttk.Treeview(wrap, columns=cols_m, show="headings", height=5)
        for c, h in zip(cols_m, hdrs_m):
            self.tree_mats.heading(c, text=h)
            self.tree_mats.column(c, width=155 if c == "nom" else 92, anchor="w" if c in ("cod", "nom") else "e")
        self.tree_mats.pack(fill="x", pady=(0, 8))
        self.tree_mats.bind("<<TreeviewSelect>>", self._on_select_mat)

        # Dos columnas inferiores: Método 1 Kardex al Estándar vs Método 2 Kardex al Real
        bot = tk.Frame(wrap, bg=BG)
        bot.pack(fill="both", expand=True)

        c1 = tk.Frame(bot, bg=BG)
        c1.pack(side="left", fill="both", expand=True, padx=(0, 6))
        tk.Label(c1, text="Contabilización PUC — Método 1: Kardex al Estándar (Reconoce 7105 en la Compra)", bg=BG, fg=OK, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.tree_puc1 = ttk.Treeview(c1, columns=["mat", "cta", "deb", "cre", "det"], show="headings", height=11)
        for c, h, w in [("mat", "Material", 145), ("cta", "Cuenta PUC", 220), ("deb", "Débito", 100), ("cre", "Crédito", 100), ("det", "Detalle", 160)]:
            self.tree_puc1.heading(c, text=h)
            self.tree_puc1.column(c, width=w, anchor="e" if c in ("deb", "cre") else "w")
        self.tree_puc1.pack(fill="both", expand=True, pady=(4, 0))

        c2 = tk.Frame(bot, bg=BG)
        c2.pack(side="left", fill="both", expand=True, padx=(6, 0))
        tk.Label(c2, text="Contabilización PUC — Método 2: Kardex al Real (Sin Variación en la Compra)", bg=BG, fg=WARN, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.tree_puc2 = ttk.Treeview(c2, columns=["mat", "cta", "deb", "cre", "det"], show="headings", height=11)
        for c, h, w in [("mat", "Material", 175), ("cta", "Cuenta PUC", 200), ("deb", "Débito", 105), ("cre", "Crédito", 105), ("det", "Detalle", 160)]:
            self.tree_puc2.heading(c, text=h)
            self.tree_puc2.column(c, width=w, anchor="e" if c in ("deb", "cre") else "w")
        self.tree_puc2.pack(fill="both", expand=True, pady=(4, 0))

    def _on_select_mat(self, _e=None) -> None:
        sel = self.tree_mats.selection()
        if not sel:
            return
        idx = self.tree_mats.index(sel[0])
        if idx < len(self.data["materiales"]):
            m = self.data["materiales"][idx]
            for k, v in self.mat_vars.items():
                v.set(str(m.get(k, 0.0)))

    def _save_mat_edit(self) -> None:
        sel = self.tree_mats.selection()
        idx = self.tree_mats.index(sel[0]) if sel else 0
        if idx >= len(self.data["materiales"]):
            return
        m = self.data["materiales"][idx]
        for k, v in self.mat_vars.items():
            m[k] = parse_float(v.get(), m[k])
        self.recalculate()

    # ------------------------------------------------------------------ Tab 2
    def _build_tab_mod_cif(self) -> None:
        wrap = tk.Frame(self.tab_mod_cif, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        ed = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        ed.pack(fill="x", pady=(0, 6))
        tk.Label(ed, text="Editar Operación MOD Seleccionada:", bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(side="left", padx=10, pady=6)
        self.op_vars = {k: tk.StringVar() for k in ("h_base_unit", "holgura_pct", "tarifa_std", "h_reales_totales", "tarifa_real")}
        for lbl, k in [("H Base/u:", "h_base_unit"), ("Holgura(0-1):", "holgura_pct"), ("Tarifa Std:", "tarifa_std"), ("H Reales:", "h_reales_totales"), ("Tarifa Real:", "tarifa_real")]:
            tk.Label(ed, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            ttk.Entry(ed, textvariable=self.op_vars[k], width=9).pack(side="left", padx=2)
        ttk.Button(ed, text="Guardar Op. MOD", style="Accent.TButton", command=self._save_op_edit).pack(side="left", padx=10, pady=5)

        self.tree_ops = ttk.Treeview(wrap, columns=["op", "hb", "holg", "hs", "ts", "hsp", "hr", "tr", "vsal", "vefi"], show="headings", height=5)
        for c, h in zip(["op", "hb", "holg", "hs", "ts", "hsp", "hr", "tr", "vsal", "vefi"],
                        ["Operación MOD", "H Base/u", "Holgura %", "H Std/u", "Tarifa Std", "Hs Permitidas", "H Reales", "Tarifa Real", "Var. Salario", "Var. Eficiencia"]):
            self.tree_ops.heading(c, text=h)
            self.tree_ops.column(c, width=190 if c == "op" else 100, anchor="w" if c == "op" else "e")
        self.tree_ops.pack(fill="x", pady=(0, 10))
        self.tree_ops.bind("<<TreeviewSelect>>", self._on_select_op)

        tk.Label(wrap, text="Consolidado de las 7 Variaciones Estándar (MPD · MOD · CIF Fijo/Variable)", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.tree_vars = ttk.Treeview(wrap, columns=["elem", "nom", "std", "real", "var", "est"], show="headings", height=11)
        for c, h, w in [("elem", "Elemento", 120), ("nom", "Variación / Concepto", 300), ("std", "Estándar / Presup.", 160), ("real", "Real", 160), ("var", "Variación", 160), ("est", "Calificación", 140)]:
            self.tree_vars.heading(c, text=h)
            self.tree_vars.column(c, width=w, anchor="e" if c in ("std", "real", "var") else "w")
        self.tree_vars.pack(fill="both", expand=True, pady=(4, 0))

    def _on_select_op(self, _e=None) -> None:
        sel = self.tree_ops.selection()
        if not sel:
            return
        idx = self.tree_ops.index(sel[0])
        if idx < len(self.data["operaciones_mod"]):
            op = self.data["operaciones_mod"][idx]
            for k, v in self.op_vars.items():
                v.set(str(op.get(k, 0.0)))

    def _save_op_edit(self) -> None:
        sel = self.tree_ops.selection()
        idx = self.tree_ops.index(sel[0]) if sel else 0
        if idx >= len(self.data["operaciones_mod"]):
            return
        op = self.data["operaciones_mod"][idx]
        for k, v in self.op_vars.items():
            op[k] = parse_float(v.get(), op[k])
        self.recalculate()

    # ------------------------------------------------------------------ Tab 3
    def _build_tab_diag(self) -> None:
        wrap = tk.Frame(self.tab_diag, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.fig = make_figure((6.4, 4.8))
        self.canvas = FigureCanvasTkAgg(self.fig, master=left)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

        right = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=480)
        right.pack(side="left", fill="both", expand=False)
        right.pack_propagate(False)
        tk.Label(right, text="Diagnóstico Automático de Causas (Guía UNAB)", bg=CARD, fg=CYAN, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        self.txt_diag = tk.Text(right, bg=PANEL, fg=TEXT, wrap="word", font=("Segoe UI", 9), relief="flat", padx=10, pady=10)
        self.txt_diag.pack(fill="both", expand=True, padx=12, pady=(4, 12))

    # ------------------------------------------------------------------ Refresh
    def recalculate(self) -> None:
        self.data["unidades_producidas"] = parse_float(self.uds_var.get(), 100.0)
        self.data["capacidad_tipo"] = self.cap_var.get()
        self.data["nop"] = parse_float(self.nop_var.get(), 320.0)
        self.data["cif_p_fijo"] = parse_float(self.cifpf_var.get(), 960_000.0)
        self.data["cif_p_variable"] = parse_float(self.cifpv_var.get(), 640_000.0)
        self.data["cif_real_total"] = parse_float(self.cifr_var.get(), 1_585_000.0)

        self.res = solve_estandar_puc(self.data)
        sym = self.moneda_var.get()
        t = self.res["tarjeta_estandar"]
        rc = self.res["resumen_compras"]
        rm = self.res["resumen_mod"]
        cif = self.res["cif"]

        self.kpi_cu_std.set(fmt_money(t["costo_estandar_unitario"], sym, 2))
        self.kpi_tst.set(fmt_money(cif["tst"], sym, 2) + f" (F:{fmt_money(cif['tst_f'], sym, 0)} + V:{fmt_money(cif['tst_v'], sym, 0)})")
        self.kpi_var_mp.set(fmt_money(rc["var_precio_neta"] + rc["var_cantidad_neta"], sym, 0))
        self.kpi_var_mod.set(fmt_money(rm["var_neta"], sym, 0))
        self.kpi_var_cif.set(fmt_money(cif["var_neta"], sym, 0))

        for trv in (self.tree_mats, self.tree_puc1, self.tree_puc2, self.tree_ops, self.tree_vars):
            trv.delete(*trv.get_children())

        for m in self.res["materiales"]:
            self.tree_mats.insert("", "end", values=[
                m["codigo"], m["nombre"], fmt_num(m["q_std_unit"], 2), fmt_money(m["p_std"], sym, 0),
                fmt_num(m["q_comprada"], 0), fmt_money(m["p_real_compra"], sym, 0),
                fmt_money(m["inv_std_compra"], sym, 0), fmt_money(m["prov_real_compra"], sym, 0),
                f"{fmt_money(m['var_precio_compra'], sym, 0)} ({m['estado_var_precio']})",
                fmt_num(m["q_usada"], 0), fmt_num(m["q_std_permitida"], 0),
                f"{fmt_money(m['var_cantidad'], sym, 0)} ({m['estado_var_cantidad']})",
            ])

        for a in self.res["asientos_estandar"]:
            self.tree_puc1.insert("", "end", values=[a["material"], a["cuenta"], fmt_money(a["debito"], sym, 0), fmt_money(a["credito"], sym, 0), a["detalle"]])

        for a in self.res["asientos_real"]:
            self.tree_puc2.insert("", "end", values=[a["material"], a["cuenta"], fmt_money(a["debito"], sym, 0), fmt_money(a["credito"], sym, 0), a["detalle"]])

        for op in self.res["operaciones_mod"]:
            self.tree_ops.insert("", "end", values=[
                op["operacion"], fmt_num(op["h_base_unit"], 2), fmt_pct(op["holgura_pct"], 0),
                fmt_num(op["h_std_unit"], 3), fmt_money(op["tarifa_std"], sym, 0),
                fmt_num(op["hs_permitidas"], 1), fmt_num(op["h_reales"], 1), fmt_money(op["tarifa_real"], sym, 0),
                f"{fmt_money(op['var_salario'], sym, 0)} ({op['estado_var_sal']})",
                f"{fmt_money(op['var_eficiencia'], sym, 0)} ({op['estado_var_efi']})",
            ])

        rows_v = [
            ("MPD", "Variación de Precio (Compra)", rc["total_estandar"], rc["total_real"], rc["var_precio_neta"]),
            ("MPD", "Variación de Cantidad (Consumo)", sum(m["q_std_permitida"] * m["p_std"] for m in self.res["materiales"]), sum(m["q_usada"] * m["p_std"] for m in self.res["materiales"]), rc["var_cantidad_neta"]),
            ("MOD", "Variación de Salario / Tarifa", rm["horas_reales"] * (rm["mod_std_aplicada"] / rm["horas_std_permitidas"] if rm["horas_std_permitidas"] else 0), rm["mod_real"], rm["var_salario"]),
            ("MOD", "Variación de Tiempo / Eficiencia", rm["mod_std_aplicada"], rm["mod_std_aplicada"] + rm["var_eficiencia"], rm["var_eficiencia"]),
            ("CIF", "Variación de Presupuesto CIF", cif["presup_flexible_hr"], cif["cif_real"], cif["var_presupuesto"]),
            ("CIF", "Variación de Capacidad / Volumen CIF", cif["nop"] * cif["tst_f"], rm["horas_reales"] * cif["tst_f"], cif["var_capacidad"]),
            ("CIF", "Variación de Eficiencia CIF", cif["cif_aplicado_std"], cif["cif_aplicado_std"] + cif["var_eficiencia"], cif["var_eficiencia"]),
        ]

        for el, nom, s_v, r_v, var_v in rows_v:
            est = "Desfavorable" if var_v > 1e-6 else ("Favorable" if var_v < -1e-6 else "Sin variación")
            self.tree_vars.insert("", "end", values=[el, nom, fmt_money(s_v, sym, 0), fmt_money(r_v, sym, 0), fmt_money(var_v, sym, 0), est])

        self._draw_chart_and_diag()

    def _draw_chart_and_diag(self) -> None:
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        rc = self.res["resumen_compras"]
        rm = self.res["resumen_mod"]
        c = self.res["cif"]

        labels = ["MPD Precio", "MPD Cant.", "MOD Sal.", "MOD Efic.", "CIF Pres.", "CIF Cap.", "CIF Efic."]
        vals = [rc["var_precio_neta"], rc["var_cantidad_neta"], rm["var_salario"], rm["var_eficiencia"], c["var_presupuesto"], c["var_capacidad"], c["var_eficiencia"]]
        colors = [ERR if v > 0 else OK for v in vals]
        ax.barh(labels[::-1], vals[::-1], color=colors[::-1])
        ax.axvline(0.0, color=TEXT, linewidth=1)
        style_mpl_ax(ax, "Variaciones (+ Desfavorable en Rojo | - Favorable en Verde)")
        self.fig.tight_layout(pad=1.6)
        self.canvas.draw_idle()

        self.txt_diag.configure(state="normal")
        self.txt_diag.delete("1.0", tk.END)
        for al in self.res["alertas_causas"]:
            self.txt_diag.insert(tk.END, f"[{al['estado'].upper()}] {al['variacion']}: {fmt_money(al['monto'], self.moneda_var.get(), 0)}\n")
            for cause in al["causas"]:
                self.txt_diag.insert(tk.END, f"   • {cause}\n")
            self.txt_diag.insert(tk.END, "\n")
        self.txt_diag.configure(state="disabled")

    def _reset_case(self) -> None:
        self.data = default_compania_x_case()
        self.uds_var.set(str(int(self.data["unidades_producidas"])))
        self.cap_var.set(self.data["capacidad_tipo"])
        self.nop_var.set(str(self.data["nop"]))
        self.cifpf_var.set(str(self.data["cif_p_fijo"]))
        self.cifpv_var.set(str(self.data["cif_p_variable"]))
        self.cifr_var.set(str(self.data["cif_real_total"]))
        self.recalculate()

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="reporte_costos_estandar_puc.xlsx",
        )
        if not path:
            return
        export_estandar_excel(self.res, Path(path))
        messagebox.showinfo("Exportado", f"Reporte guardado en:\n{path}")


if __name__ == "__main__":
    EstandarPucApp().mainloop()
