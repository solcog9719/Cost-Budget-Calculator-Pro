# -*- coding: utf-8 -*-
"""Cost & Quantity Sensitivity Scenarios + Cost-Volume-Profit (CVU) Break-Even Tab."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from engine.i18n import tr
from engine.scenarios_cvu import CVU_PERIOD_FACTORS, compute_cvu_model, simulate_cost_quantity_scenarios
from engine.storage import CostingRepository

BG = "#0F172A"
PANEL = "#111827"
CARD = "#1F2937"
TEXT = "#E5E7EB"
MUTED = "#9CA3AF"
ACCENT = "#2563EB"
OK = "#10B981"
WARN = "#F59E0B"
ERR = "#EF4444"
CYAN = "#38BDF8"
BORDER = "#334155"


def _fmt(v: float, dec: int = 0) -> str:
    return f"$ {v:,.{dec}f}"


def _pct(v: float) -> str:
    return f"{v * 100:,.2f}%"


class EscenariosCvuTab(ttk.Frame):
    def __init__(
        self,
        parent: tk.Misc,
        repo: CostingRepository,
        on_status: Callable[[str], None],
        get_lang: Callable[[], str] = lambda: "es",
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.on_status = on_status
        self.get_lang = get_lang

        self.price_deltas: dict[str, dict[str, float]] = {}
        self.qty_deltas: dict[str, dict[str, float]] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        lang = self.get_lang()
        self.sub_nb = ttk.Notebook(self)
        self.sub_nb.pack(fill="both", expand=True, padx=4, pady=4)

        self.tab_scen = ttk.Frame(self.sub_nb)
        self.tab_cvu = ttk.Frame(self.sub_nb)
        for fr, ttl in zip((self.tab_scen, self.tab_cvu), tr(lang, "sc_subtabs")):
            self.sub_nb.add(fr, text=f"  {ttl}  ")

        self._build_scenarios_panel()
        self._build_cvu_panel()

    # ------------------------------------------------------------------ 1. Scenarios
    def _build_scenarios_panel(self) -> None:
        ctrl = tk.Frame(self.tab_scen, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        ctrl.pack(fill="x", padx=6, pady=6)

        self.var_g_price = tk.StringVar(value="0")
        self.var_g_qty = tk.StringVar(value="0")
        self.var_item_sel = tk.StringVar()
        self.var_i_ppct = tk.StringVar(value="10")
        self.var_i_qpct = tk.StringVar(value="0")

        r1 = tk.Frame(ctrl, bg=CARD)
        r1.pack(fill="x", pady=(0, 6))
        tk.Label(r1, text="Ajuste Global Precio (%):", bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ttk.Entry(r1, textvariable=self.var_g_price, width=7).pack(side="left", padx=(0, 12))
        tk.Label(r1, text="Ajuste Global Cantidad (%):", bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        ttk.Entry(r1, textvariable=self.var_g_qty, width=7).pack(side="left", padx=(0, 12))
        lang = self.get_lang()
        self.btn_sc_sim = ttk.Button(r1, text=tr(lang, "sc_btn_sim"), style="Accent.TButton", command=self._render_scenarios)
        self.btn_sc_sim.pack(side="left", padx=4)
        self.btn_sc_rst = ttk.Button(r1, text=tr(lang, "sc_btn_rst"), style="Ghost.TButton", command=self._reset_scenarios)
        self.btn_sc_rst.pack(side="left", padx=4)

        self.var_scen_kpi = tk.StringVar()
        tk.Label(r1, textvariable=self.var_scen_kpi, bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(side="right")

        r2 = tk.Frame(ctrl, bg=PANEL, padx=8, pady=6)
        r2.pack(fill="x")
        tk.Label(r2, text="Ajuste por Insumo:", bg=PANEL, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        self.cb_scen_sup = ttk.Combobox(r2, textvariable=self.var_item_sel, state="readonly", width=26)
        self.cb_scen_sup.pack(side="left", padx=(0, 10))
        tk.Label(r2, text="Δ Precio (%):", bg=PANEL, fg=TEXT).pack(side="left", padx=(0, 3))
        ttk.Entry(r2, textvariable=self.var_i_ppct, width=7).pack(side="left", padx=(0, 10))
        tk.Label(r2, text="Δ Cantidad (%):", bg=PANEL, fg=TEXT).pack(side="left", padx=(0, 3))
        ttk.Entry(r2, textvariable=self.var_i_qpct, width=7).pack(side="left", padx=(0, 10))
        self.btn_sc_add = ttk.Button(r2, text=tr(lang, "sc_btn_add"), style="Success.TButton", command=self._add_supply_delta)
        self.btn_sc_add.pack(side="left", padx=4)

        self.var_deltas_lbl = tk.StringVar(value="Sin ajustes individuales activos (solo globales).")
        tk.Label(ctrl, textvariable=self.var_deltas_lbl, bg=CARD, fg=WARN, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(5, 0))

        body = ttk.Frame(self.tab_scen)
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self.tree_scen = ttk.Treeview(
            body,
            columns=["prod", "cat", "cb", "ce", "dc", "dcp", "pv", "mb", "me", "psug"],
            show="headings",
            height=15,
        )
        for cid, txt, w, anc in [
            ("prod", "Producto", 210, "w"),
            ("cat", "Cat.", 85, "w"),
            ("cb", "CPT Base", 88, "e"),
            ("ce", "CPT Escen.", 88, "e"),
            ("dc", "Δ Costo $", 78, "e"),
            ("dcp", "Δ Costo %", 75, "e"),
            ("pv", "Precio Act.", 88, "e"),
            ("mb", "Margen Base", 82, "e"),
            ("me", "Margen Esc.", 82, "e"),
            ("psug", "Precio Sug.", 88, "e"),
        ]:
            self.tree_scen.heading(cid, text=txt, anchor=anc)
            self.tree_scen.column(cid, width=w, anchor=anc)
        self.tree_scen.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.scen_chart_wrap = ttk.Frame(body)
        self.scen_chart_wrap.grid(row=0, column=1, sticky="nsew")

    def _add_supply_delta(self) -> None:
        nm = self.var_item_sel.get().strip()
        if not nm:
            return
        try:
            pp = float(self.var_i_ppct.get() or 0.0) / 100.0
            qp = float(self.var_i_qpct.get() or 0.0) / 100.0
        except ValueError:
            messagebox.showwarning("Valor invalido", "Ingresa porcentajes numericos validos.", parent=self)
            return
        self.price_deltas[nm] = {"pct": pp, "abs": 0.0}
        self.qty_deltas[nm] = {"pct": qp, "abs": 0.0}
        self._render_scenarios()

    def _reset_scenarios(self) -> None:
        self.price_deltas.clear()
        self.qty_deltas.clear()
        self.var_g_price.set("0")
        self.var_g_qty.set("0")
        self._render_scenarios()

    def _render_scenarios(self) -> None:
        prods = self.repo.list_products()
        cfg = self.repo.get_config()
        try:
            gp = float(self.var_g_price.get() or 0.0) / 100.0
            gq = float(self.var_g_qty.get() or 0.0) / 100.0
        except ValueError:
            gp, gq = 0.0, 0.0

        sim = simulate_cost_quantity_scenarios(
            prods,
            price_deltas=self.price_deltas,
            qty_deltas=self.qty_deltas,
            global_price_pct=gp,
            global_qty_pct=gq,
            pricing_mode=cfg["pricing_mode"],
        )

        if self.price_deltas:
            parts = [f"{k}: P{self.price_deltas[k]['pct']:+.0%} / Q{self.qty_deltas[k]['pct']:+.0%}" for k in self.price_deltas]
            self.var_deltas_lbl.set("Ajustes por insumo: " + "  |  ".join(parts))
        else:
            self.var_deltas_lbl.set("Sin ajustes individuales activos (solo globales).")

        self.var_scen_kpi.set(
            f"Δ CPT Promedio: {sim['avg_delta_cpt_pct']:+.2%}   |   Margen Base: {_pct(sim['avg_margin_base'])} → Escenario: {_pct(sim['avg_margin_escenario'])}"
        )

        for iid in self.tree_scen.get_children():
            self.tree_scen.delete(iid)
        for r in sim["rows"]:
            self.tree_scen.insert(
                "",
                "end",
                values=[
                    r["name"],
                    r["category"],
                    _fmt(r["cpt_base"]),
                    _fmt(r["cpt_escenario"]),
                    _fmt(r["delta_cpt"]),
                    f"{r['delta_cpt_pct']:+.1%}",
                    _fmt(r["precio_actual"]),
                    _pct(r["margen_base"]),
                    _pct(r["margen_escenario"]),
                    _fmt(r["precio_sugerido"]),
                ],
            )

        for w in self.scen_chart_wrap.winfo_children():
            w.destroy()
        fig = Figure(figsize=(5.2, 4.2), dpi=92, facecolor=BG)
        fig.subplots_adjust(left=0.32, right=0.95, top=0.90, bottom=0.10)
        ax = fig.add_subplot(1, 1, 1)
        ax.set_facecolor(CARD)
        ax.tick_params(colors=TEXT, labelsize=7.5)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        top_r = sim["rows"][:10]
        if top_r:
            y = np.arange(len(top_r))
            h = 0.36
            ax.barh(y - h / 2, [r["margen_base"] * 100 for r in top_r], height=h, color=ACCENT, label="Margen Base %")
            ax.barh(y + h / 2, [r["margen_escenario"] * 100 for r in top_r], height=h, color=WARN, label="Margen Escenario %")
            ax.set_yticks(y)
            ax.set_yticklabels([r["name"][:22] for r in top_r], fontsize=7.5)
            ax.invert_yaxis()
            ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)
        ax.set_title(tr(self.get_lang(), "sc_ch"), color=TEXT, fontsize=9.5, fontweight="bold")
        canvas = FigureCanvasTkAgg(fig, master=self.scen_chart_wrap)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------------------------ 2. CVU Model
    def _build_cvu_panel(self) -> None:
        top = tk.Frame(self.tab_cvu, bg=PANEL, padx=10, pady=8)
        top.pack(fill="x")

        lang = self.get_lang()
        per_vals = tr(lang, "cvu_periods")
        self.var_cvu_per = tk.StringVar(value=per_vals[0])
        self.var_cvu_profit = tk.StringVar(value="2000000")

        tk.Label(top, text="Periodo:", bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        self.cb_cvu_per = ttk.Combobox(top, textvariable=self.var_cvu_per, values=per_vals, state="readonly", width=12)
        self.cb_cvu_per.pack(side="left", padx=(0, 12))
        self.cb_cvu_per.bind("<<ComboboxSelected>>", lambda _e: self._render_cvu())

        tk.Label(top, text="Meta Utilidad Deseada ($):", bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        ttk.Entry(top, textvariable=self.var_cvu_profit, width=14).pack(side="left", padx=(0, 8))
        self.btn_cvu_calc = ttk.Button(top, text=tr(lang, "cvu_btn_calc"), style="Accent.TButton", command=self._render_cvu)
        self.btn_cvu_calc.pack(side="left")

        self.cvu_kpi_row = ttk.Frame(self.tab_cvu)
        self.cvu_kpi_row.pack(fill="x", padx=6, pady=(6, 4))
        for i in range(5):
            self.cvu_kpi_row.columnconfigure(i, weight=1, uniform="cvuk")

        body = ttk.Frame(self.tab_cvu)
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self.cvu_left_nb = ttk.Notebook(body)
        self.cvu_left_nb.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        t_multi = ttk.Frame(self.cvu_left_nb)
        t_uni = ttk.Frame(self.cvu_left_nb)
        t_check = ttk.Frame(self.cvu_left_nb)
        for fr, ttl in zip((t_multi, t_uni, t_check), tr(lang, "cvu_subtabs")):
            self.cvu_left_nb.add(fr, text=f"  {ttl}  ")

        self.tree_cvu_multi = ttk.Treeview(
            t_multi,
            columns=["prod", "qty", "sh", "mcu", "peu", "pep", "meta"],
            show="headings",
            height=13,
        )
        for cid, txt, w, anc in [
            ("prod", "Producto", 180, "w"),
            ("qty", "Plan U.", 60, "e"),
            ("sh", "Mix %", 60, "e"),
            ("mcu", "MC Unit.", 78, "e"),
            ("peu", "PE (U.)", 68, "e"),
            ("pep", "PE ($)", 92, "e"),
            ("meta", "Meta Util. (U)", 85, "e"),
        ]:
            self.tree_cvu_multi.heading(cid, text=txt, anchor=anc)
            self.tree_cvu_multi.column(cid, width=w, anchor=anc)
        self.tree_cvu_multi.pack(fill="both", expand=True)

        self.tree_cvu_uni = ttk.Treeview(
            t_uni,
            columns=["prod", "pv", "cpt", "mcu", "mcp", "peu", "pep"],
            show="headings",
            height=13,
        )
        for cid, txt, w, anc in [
            ("prod", "Producto", 190, "w"),
            ("pv", "Precio", 80, "e"),
            ("cpt", "Costo Var.", 80, "e"),
            ("mcu", "MC ($)", 80, "e"),
            ("mcp", "MC (%)", 65, "e"),
            ("peu", "PE Uniprod (U)", 95, "e"),
            ("pep", "PE ($)", 100, "e"),
        ]:
            self.tree_cvu_uni.heading(cid, text=txt, anchor=anc)
            self.tree_cvu_uni.column(cid, width=w, anchor=anc)
        self.tree_cvu_uni.pack(fill="both", expand=True)

        self.tree_cvu_check = ttk.Treeview(t_check, columns=["con", "pe", "plan"], show="headings", height=12)
        for cid, txt, w, anc in [
            ("con", "Concepto Contable CVU", 240, "w"),
            ("pe", "En Punto de Equilibrio", 160, "e"),
            ("plan", "Con Demanda Planeada", 160, "e"),
        ]:
            self.tree_cvu_check.heading(cid, text=txt, anchor=anc)
            self.tree_cvu_check.column(cid, width=w, anchor=anc)
        self.tree_cvu_check.pack(fill="both", expand=True)

        self.cvu_chart_wrap = ttk.Frame(body)
        self.cvu_chart_wrap.grid(row=0, column=1, sticky="nsew")

    def _render_cvu(self) -> None:
        prods = self.repo.list_products()
        fc_sum = self.repo.get_fixed_costs_summary()
        try:
            target_p = float(self.var_cvu_profit.get() or 0.0)
        except ValueError:
            target_p = 0.0

        p_idx = max(0, self.cb_cvu_per.current())
        canon_periods = list(CVU_PERIOD_FACTORS.keys())
        p_canon = canon_periods[p_idx] if p_idx < len(canon_periods) else "Mensual"
        cvu = compute_cvu_model(prods, fc_sum["total_mensual"], period_label=p_canon, target_profit=target_p)

        for w in self.cvu_kpi_row.winfo_children():
            w.destroy()
        gao_txt = f"{cvu['gao']:.2f}x" if cvu["gao"] is not None else "N/D"
        kpis = [
            (f"COSTOS FIJOS ({cvu['period_label'].upper()})", _fmt(cvu["fixed_costs"]), f"MC Ponderado: {_fmt(cvu['weighted_mc_unit'])}/u", WARN),
            ("PUNTO DE EQUILIBRIO", _fmt(cvu["pe_total_revenue"]), f"{cvu['pe_total_units']:,.1f} unidades mix", ACCENT),
            ("MARGEN DE SEGURIDAD", _fmt(cvu["safety_margin_pesos"]), f"{_pct(cvu['safety_margin_pct'])} sobre PE", OK if cvu["safety_margin_pesos"] >= 0 else ERR),
            ("GAO (APALANCAMIENTO OP.)", gao_txt, f"MC / Costo Fijo: {cvu['gao_cf']:.2f}x", CYAN),
            (f"META P/ GANAR {_fmt(cvu['target_profit'])}", _fmt(cvu["target_revenue_needed"]), f"{cvu['target_total_units']:,.1f} unidades mix", OK),
        ]
        for idx, (lbl, val, sub, col) in enumerate(kpis):
            c = tk.Frame(self.cvu_kpi_row, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            c.grid(row=0, column=idx, sticky="nsew", padx=3, pady=2)
            tk.Frame(c, bg=col, height=3).pack(fill="x")
            b = tk.Frame(c, bg=CARD, padx=8, pady=6)
            b.pack(fill="both", expand=True)
            tk.Label(b, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=val, bg=CARD, fg=TEXT, font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=sub, bg=CARD, fg=col, font=("Segoe UI", 8), anchor="w").pack(fill="x")

        for trv in (self.tree_cvu_multi, self.tree_cvu_uni, self.tree_cvu_check):
            for iid in trv.get_children():
                trv.delete(iid)

        for r in cvu["multiproduct"]:
            self.tree_cvu_multi.insert(
                "",
                "end",
                values=[
                    r["name"],
                    f"{r['qty_plan']:,.1f}",
                    _pct(r["share"]),
                    _fmt(r["mc_unit"]),
                    f"{r['pe_unidades']:,.1f}",
                    _fmt(r["pe_pesos"]),
                    f"{r['meta_unidades_utilidad']:,.1f}",
                ],
            )
        for r in cvu["uniproduct"]:
            self.tree_cvu_uni.insert(
                "",
                "end",
                values=[
                    r["name"],
                    _fmt(r["precio"]),
                    _fmt(r["cpt"]),
                    _fmt(r["mc_unit"]),
                    _pct(r["mc_pct"]),
                    f"{r['pe_unidades']:,.1f}" if r["pe_unidades"] is not None else "N/D",
                    _fmt(r["pe_pesos"]) if r["pe_pesos"] is not None else "N/D",
                ],
            )
        for label, pe_v, pl_v in [
            ("Unidades Totales (Mix)", f"{cvu['pe_total_units']:,.2f}", f"{cvu['total_qty_plan']:,.2f}"),
            ("Ventas Totales ($)", _fmt(cvu["pe_total_revenue"]), _fmt(cvu["total_revenue"])),
            ("(-) Costos Variables", _fmt(-cvu["pe_total_variable"]), _fmt(-cvu["total_variable_cost"])),
            ("(=) Margen de Contribucion", _fmt(cvu["pe_mc_check"]), _fmt(cvu["total_contribution"])),
            ("(-) Costos Fijos", _fmt(-cvu["fixed_costs"]), _fmt(-cvu["fixed_costs"])),
            ("(=) Utilidad Operativa", _fmt(cvu["pe_profit_check"]), _fmt(cvu["operating_profit"])),
        ]:
            self.tree_cvu_check.insert("", "end", values=[label, pe_v, pl_v])

        for w in self.cvu_chart_wrap.winfo_children():
            w.destroy()
        fig = Figure(figsize=(5.4, 4.2), dpi=92, facecolor=BG)
        fig.subplots_adjust(left=0.16, right=0.96, top=0.88, bottom=0.14)
        ax = fig.add_subplot(1, 1, 1)
        ax.set_facecolor(CARD)
        ax.tick_params(colors=TEXT, labelsize=8)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        xs = cvu["curve_x"]
        ax.plot(xs, [v / 1e6 for v in cvu["curve_rev"]], color=OK, lw=2.2, label="Ingresos ($ M)")
        ax.plot(xs, [v / 1e6 for v in cvu["curve_total_cost"]], color=ERR, lw=2.2, label="Costo Total ($ M)")
        ax.plot(xs, [v / 1e6 for v in cvu["curve_fixed"]], color=WARN, lw=1.6, linestyle="--", label="Costo Fijo ($ M)")
        if cvu["pe_total_units"] > 0:
            ax.scatter([cvu["pe_total_units"]], [cvu["pe_total_revenue"] / 1e6], color=CYAN, s=70, zorder=5, label=f"PE ({cvu['pe_total_units']:,.0f} u)")
        ax.set_title(f"{tr(self.get_lang(), 'cvu_ch')} ({self.var_cvu_per.get().upper()})", color=TEXT, fontsize=9.5, fontweight="bold")
        ax.set_xlabel("Unidades Vendidas (Mix)", color=TEXT, fontsize=8)
        ax.set_ylabel("Millones ($)", color=TEXT, fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.22, color=MUTED)
        ax.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)
        canvas = FigureCanvasTkAgg(fig, master=self.cvu_chart_wrap)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def apply_language(self, lang: str) -> None:
        for idx, ttl in enumerate(tr(lang, "sc_subtabs")):
            self.sub_nb.tab(idx, text=f"  {ttl}  ")
        self.btn_sc_sim.configure(text=tr(lang, "sc_btn_sim"))
        self.btn_sc_rst.configure(text=tr(lang, "sc_btn_rst"))
        self.btn_sc_add.configure(text=tr(lang, "sc_btn_add"))

        cur_p = max(0, self.cb_cvu_per.current())
        p_opts = tr(lang, "cvu_periods")
        self.cb_cvu_per["values"] = p_opts
        self.var_cvu_per.set(p_opts[min(cur_p, len(p_opts) - 1)])
        self.btn_cvu_calc.configure(text=tr(lang, "cvu_btn_calc"))
        for idx, ttl in enumerate(tr(lang, "cvu_subtabs")):
            self.cvu_left_nb.tab(idx, text=f"  {ttl}  ")
        self.refresh()

    def refresh(self) -> None:
        sups = [s["name"] for s in self.repo.list_supplies()]
        self.cb_scen_sup["values"] = sups
        if sups and self.var_item_sel.get() not in sups:
            self.var_item_sel.set(sups[0])
        self._render_scenarios()
        self._render_cvu()
