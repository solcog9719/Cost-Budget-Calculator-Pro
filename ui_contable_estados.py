# -*- coding: utf-8 -*-
"""Accounting Ledger (POS Sales + Fixed Cost Payments + Journal) and 3 Financial Statements + KPI Dashboard."""

from __future__ import annotations

from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from engine.accounting import PAYMENT_METHODS
from engine.costing import FIXED_COST_TYPES
from engine.i18n import tr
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
SECTION_BG = "#1E3A5F"


def _fmt(v: float, dec: int = 0) -> str:
    return f"$ {v:,.{dec}f}"


def _pct(v: float) -> str:
    return f"{v * 100:,.2f}%"


class SistemaContableTab(ttk.Frame):
    """Sub-module for operational Accounting: POS Sales, Fixed Cost Payments, Journal & Opening Balances."""

    def __init__(
        self,
        parent: tk.Misc,
        repo: CostingRepository,
        on_data_changed: Callable[[], None],
        on_status: Callable[[str], None],
        get_lang: Callable[[], str] = lambda: "es",
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.on_data_changed = on_data_changed
        self.on_status = on_status
        self.get_lang = get_lang
        self._prod_map: dict[str, dict[str, Any]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        lang = self.get_lang()
        self.sub_nb = ttk.Notebook(self)
        self.sub_nb.pack(fill="both", expand=True, padx=4, pady=4)

        self.tab_pos = ttk.Frame(self.sub_nb)
        self.tab_fcp = ttk.Frame(self.sub_nb)
        self.tab_journal = ttk.Frame(self.sub_nb)
        for fr, ttl in zip((self.tab_pos, self.tab_fcp, self.tab_journal), tr(lang, "acc_subtabs")):
            self.sub_nb.add(fr, text=f"  {ttl}  ")

        self._build_pos_tab()
        self._build_fcp_tab()
        self._build_journal_tab()

    def _build_pos_tab(self) -> None:
        form = tk.Frame(self.tab_pos, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        form.pack(fill="x", padx=6, pady=6)

        self.var_v_fecha = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.var_v_cli = tk.StringVar(value="Cliente Mostrador")
        self.var_v_mp = tk.StringVar(value="nequi")
        self.var_v_prod = tk.StringVar()
        self.var_v_qty = tk.StringVar(value="1")
        self.var_v_price = tk.StringVar(value="0")
        self.var_v_desc = tk.StringVar(value="0")
        self.var_v_kardex = tk.BooleanVar(value=True)

        r1 = tk.Frame(form, bg=CARD)
        r1.pack(fill="x", pady=(0, 5))
        self.cb_v_prod = ttk.Combobox(r1, textvariable=self.var_v_prod, state="readonly", width=34)
        self.cb_v_prod.bind("<<ComboboxSelected>>", lambda _e: self._on_sale_prod_selected())

        for lbl, w in [
            ("Fecha:", ttk.Entry(r1, textvariable=self.var_v_fecha, width=11)),
            ("Cliente:", ttk.Entry(r1, textvariable=self.var_v_cli, width=20)),
            ("Medio Pago:", ttk.Combobox(r1, textvariable=self.var_v_mp, values=PAYMENT_METHODS, state="readonly", width=12)),
            ("Producto:", self.cb_v_prod),
        ]:
            tk.Label(r1, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 8))

        r2 = tk.Frame(form, bg=CARD)
        r2.pack(fill="x")
        for lbl, w in [
            ("Cantidad:", ttk.Entry(r2, textvariable=self.var_v_qty, width=8)),
            ("Precio Unit. ($):", ttk.Entry(r2, textvariable=self.var_v_price, width=12)),
            ("Descuento ($):", ttk.Entry(r2, textvariable=self.var_v_desc, width=10)),
        ]:
            tk.Label(r2, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 8))

        lang = self.get_lang()
        self.chk_v_kardex = ttk.Checkbutton(r2, text=tr(lang, "acc_chk_kardex"), variable=self.var_v_kardex)
        self.chk_v_kardex.pack(side="left", padx=8)
        self.btn_v_del = ttk.Button(r2, text=tr(lang, "acc_btn_del_sale"), style="Danger.TButton", command=self._delete_sale)
        self.btn_v_del.pack(side="right", padx=3)
        self.btn_v_save = ttk.Button(r2, text=tr(lang, "acc_btn_sale"), style="Success.TButton", command=self._save_sale)
        self.btn_v_save.pack(side="right", padx=3)

        self.var_pos_summary = tk.StringVar()
        tk.Label(self.tab_pos, textvariable=self.var_pos_summary, bg=BG, fg=OK, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", padx=8, pady=(0, 4))

        cols = ["id", "fecha", "cli", "mp", "prod", "cat", "qty", "pv", "desc", "neto", "cogs"]
        self.tree_sales = ttk.Treeview(self.tab_pos, columns=cols, show="headings", height=16)
        for cid, txt, w, anc in [
            ("id", "#", 45, "center"),
            ("fecha", "Fecha", 88, "center"),
            ("cli", "Cliente", 145, "w"),
            ("mp", "Pago", 90, "center"),
            ("prod", "Producto", 240, "w"),
            ("cat", "Categoria", 100, "w"),
            ("qty", "Cant.", 60, "e"),
            ("pv", "Precio U.", 90, "e"),
            ("desc", "Descuento", 80, "e"),
            ("neto", "Venta Neta", 105, "e"),
            ("cogs", "Costo Receta", 95, "e"),
        ]:
            self.tree_sales.heading(cid, text=txt, anchor=anc)
            self.tree_sales.column(cid, width=w, anchor=anc)
        self.tree_sales.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _build_fcp_tab(self) -> None:
        form = tk.Frame(self.tab_fcp, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        form.pack(fill="x", padx=6, pady=6)

        self.var_f_fecha = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.var_f_tipo = tk.StringVar(value="alquileres")
        self.var_f_con = tk.StringVar(value="Pago mensual")
        self.var_f_imp = tk.StringVar(value="0")
        self.var_f_mp = tk.StringVar(value="banco")
        self.var_f_est = tk.StringVar(value="Pagado")

        r1 = tk.Frame(form, bg=CARD)
        r1.pack(fill="x", pady=(0, 5))
        for lbl, w in [
            ("Fecha:", ttk.Entry(r1, textvariable=self.var_f_fecha, width=11)),
            ("Categoria:", ttk.Combobox(r1, textvariable=self.var_f_tipo, values=FIXED_COST_TYPES + ["Chef", "Auxiliar de cocina", "Atencion al cliente"], width=25)),
            ("Concepto:", ttk.Entry(r1, textvariable=self.var_f_con, width=26)),
        ]:
            tk.Label(r1, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 8))

        r2 = tk.Frame(form, bg=CARD)
        r2.pack(fill="x")
        for lbl, w in [
            ("Importe ($):", ttk.Entry(r2, textvariable=self.var_f_imp, width=13)),
            ("Medio Pago:", ttk.Combobox(r2, textvariable=self.var_f_mp, values=["banco", "efectivo", "nequi", "credito"], state="readonly", width=11)),
            ("Estado:", ttk.Combobox(r2, textvariable=self.var_f_est, values=["Pagado", "Por Pagar"], state="readonly", width=11)),
        ]:
            tk.Label(r2, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 8))

        lang = self.get_lang()
        self.btn_fcp_del = ttk.Button(r2, text=tr(lang, "acc_btn_del_fcp"), style="Danger.TButton", command=self._delete_fc_payment)
        self.btn_fcp_del.pack(side="right", padx=3)
        self.btn_fcp_post = ttk.Button(r2, text=tr(lang, "acc_btn_post_fc"), style="Warn.TButton", command=self._post_monthly_fixed_costs)
        self.btn_fcp_post.pack(side="right", padx=3)
        self.btn_fcp_save = ttk.Button(r2, text=tr(lang, "acc_btn_fcp"), style="Success.TButton", command=self._save_fc_payment)
        self.btn_fcp_save.pack(side="right", padx=3)

        self.tree_fcp = ttk.Treeview(self.tab_fcp, columns=["id", "fecha", "tipo", "con", "imp", "mp", "est", "nota"], show="headings", height=16)
        for cid, txt, w, anc in [
            ("id", "#", 45, "center"),
            ("fecha", "Fecha", 90, "center"),
            ("tipo", "Categoria", 200, "w"),
            ("con", "Concepto", 220, "w"),
            ("imp", "Importe ($)", 120, "e"),
            ("mp", "Medio", 90, "center"),
            ("est", "Estado", 95, "center"),
            ("nota", "Nota", 200, "w"),
        ]:
            self.tree_fcp.heading(cid, text=txt, anchor=anc)
            self.tree_fcp.column(cid, width=w, anchor=anc)
        self.tree_fcp.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _build_journal_tab(self) -> None:
        cfg_box = tk.Frame(self.tab_journal, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        cfg_box.pack(fill="x", padx=6, pady=6)
        tk.Label(cfg_box, text="⚖️ SALDOS INICIALES & POLITICAS CONTABLES", bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 5))

        grid = tk.Frame(cfg_box, bg=CARD)
        grid.pack(fill="x")
        self._acfg_vars: dict[str, tk.StringVar] = {}
        fields = [
            ("caja_inicial", "Caja Inicial ($):"),
            ("banco_inicial", "Bancos / Nequi Ini. ($):"),
            ("equipos_bruto", "Equipos / PPE Bruto ($):"),
            ("depreciacion_acum_inicial", "Dep. Acum. Inicial ($):"),
            ("depreciacion_periodo", "Depreciacion Periodo ($):"),
            ("obligaciones_financieras", "Deuda Financiera ($):"),
            ("tasa_impuestos", "Impuesto Renta (%):"),
        ]
        for idx, (k, lbl) in enumerate(fields):
            r, c = divmod(idx, 4)
            tk.Label(grid, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).grid(row=r, column=c * 2, sticky="w", padx=(4, 3), pady=3)
            var = tk.StringVar()
            ttk.Entry(grid, textvariable=var, width=14).grid(row=r, column=c * 2 + 1, sticky="w", padx=(0, 12), pady=3)
            self._acfg_vars[k] = var
        self.btn_bal_save = ttk.Button(grid, text=tr(self.get_lang(), "acc_btn_bal"), style="Success.TButton", command=self._save_accounting_cfg)
        self.btn_bal_save.grid(row=1, column=7, sticky="e", padx=4)

        self.var_journal_check = tk.StringVar()
        tk.Label(self.tab_journal, textvariable=self.var_journal_check, bg=BG, fg=OK, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", padx=8, pady=(0, 4))

        self.tree_journal = ttk.Treeview(self.tab_journal, columns=["cta", "debe", "haber", "con"], show="headings", height=15)
        for cid, txt, w, anc in [
            ("cta", "Cuenta Contable", 280, "w"),
            ("debe", "Debe ($)", 150, "e"),
            ("haber", "Haber ($)", 150, "e"),
            ("con", "Concepto del Asiento", 340, "w"),
        ]:
            self.tree_journal.heading(cid, text=txt, anchor=anc)
            self.tree_journal.column(cid, width=w, anchor=anc)
        self.tree_journal.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _on_sale_prod_selected(self) -> None:
        p = self._prod_map.get(self.var_v_prod.get())
        if p:
            self.var_v_price.set(f"{p['precio_venta']:.0f}")

    def _save_sale(self) -> None:
        p = self._prod_map.get(self.var_v_prod.get())
        if not p:
            messagebox.showwarning("Producto", "Selecciona un producto.", parent=self)
            return
        try:
            self.repo.record_sale(
                fecha=self.var_v_fecha.get(),
                cliente=self.var_v_cli.get(),
                medio_pago=self.var_v_mp.get(),
                product_id=p["id"],
                cantidad=float(self.var_v_qty.get() or 1.0),
                precio_unitario=float(self.var_v_price.get() or p["precio_venta"]),
                descuento=float(self.var_v_desc.get() or 0.0),
                auto_deduct_kardex=bool(self.var_v_kardex.get()),
            )
            self.on_data_changed()
            self.on_status(f"Venta registrada ({p['name']}).")
        except Exception as exc:
            messagebox.showerror("Error registrando venta", str(exc), parent=self)

    def _delete_sale(self) -> None:
        sel = self.tree_sales.selection()
        if not sel:
            return
        self.repo.delete_sale(int(sel[0]))
        self.on_data_changed()
        self.on_status("Venta anulada y movimiento Kardex revertido.")

    def _save_fc_payment(self) -> None:
        try:
            self.repo.record_fixed_cost_payment(
                fecha=self.var_f_fecha.get(),
                tipo=self.var_f_tipo.get(),
                concepto=self.var_f_con.get(),
                importe=float(self.var_f_imp.get() or 0.0),
                medio_pago=self.var_f_mp.get(),
                estado=self.var_f_est.get(),
            )
            self.on_data_changed()
            self.on_status("Pago/gasto fijo registrado en contabilidad.")
        except Exception as exc:
            messagebox.showerror("Error registrando egreso", str(exc), parent=self)

    def _delete_fc_payment(self) -> None:
        sel = self.tree_fcp.selection()
        if not sel:
            return
        self.repo.delete_fixed_cost_payment(int(sel[0]))
        self.on_data_changed()

    def _post_monthly_fixed_costs(self) -> None:
        fc_items = self.repo.list_fixed_costs()
        f_dt = self.var_f_fecha.get().strip() or date.today().strftime("%Y-%m-%d")
        for fc in fc_items:
            if fc["promedio_mensual"] > 0:
                self.repo.record_fixed_cost_payment(
                    fecha=f_dt,
                    tipo=fc["tipo"],
                    concepto=fc["concepto"],
                    importe=fc["promedio_mensual"],
                    medio_pago="banco",
                    estado="Pagado",
                    nota="Causacion automatica catalogo costos fijos",
                )
        self.on_data_changed()
        self.on_status(f"Registrados {len(fc_items)} egresos fijos del periodo.")

    def _save_accounting_cfg(self) -> None:
        try:
            upd = {}
            for k, var in self._acfg_vars.items():
                val = float(var.get() or 0.0)
                upd[k] = (val / 100.0) if k == "tasa_impuestos" else val
            self.repo.update_accounting_config(**upd)
            self.on_data_changed()
            self.on_status("Saldos iniciales contables guardados.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    def apply_language(self, lang: str) -> None:
        for idx, ttl in enumerate(tr(lang, "acc_subtabs")):
            self.sub_nb.tab(idx, text=f"  {ttl}  ")
        self.chk_v_kardex.configure(text=tr(lang, "acc_chk_kardex"))
        self.btn_v_save.configure(text=tr(lang, "acc_btn_sale"))
        self.btn_v_del.configure(text=tr(lang, "acc_btn_del_sale"))
        self.btn_fcp_save.configure(text=tr(lang, "acc_btn_fcp"))
        self.btn_fcp_post.configure(text=tr(lang, "acc_btn_post_fc"))
        self.btn_fcp_del.configure(text=tr(lang, "acc_btn_del_fcp"))
        self.btn_bal_save.configure(text=tr(lang, "acc_btn_bal"))
        self.refresh()

    def refresh(self) -> None:
        prods = self.repo.list_products()
        self._prod_map = {p["name"]: p for p in prods}
        pnames = list(self._prod_map.keys())
        self.cb_v_prod["values"] = pnames
        if pnames and self.var_v_prod.get() not in self._prod_map:
            self.var_v_prod.set(pnames[0])
            self._on_sale_prod_selected()

        sales = self.repo.list_sales()
        for iid in self.tree_sales.get_children():
            self.tree_sales.delete(iid)
        tot_bruto = sum(s["ventas_brutas"] for s in sales)
        tot_desc = sum(s["descuento"] for s in sales)
        tot_neto = sum(s["ventas_netas"] for s in sales)
        self.var_pos_summary.set(
            f"Pedidos: {len(sales)}   |   Ventas Brutas: {_fmt(tot_bruto)}   |   Descuentos: {_fmt(tot_desc)}   |   "
            f"Ventas Netas: {_fmt(tot_neto)}   |   Ticket Promedio: {_fmt(tot_neto / len(sales) if sales else 0)}"
        )
        for s in sales:
            self.tree_sales.insert(
                "",
                "end",
                iid=str(s["id"]),
                values=[
                    s["id"],
                    s["fecha"],
                    s["cliente"],
                    s["medio_pago"],
                    s["product_name"],
                    s["categoria"],
                    f"{s['cantidad']:,.0f}",
                    _fmt(s["precio_unitario"]),
                    _fmt(s["descuento"]),
                    _fmt(s["ventas_netas"]),
                    _fmt(s["costo_unitario"] * s["cantidad"]),
                ],
            )

        for iid in self.tree_fcp.get_children():
            self.tree_fcp.delete(iid)
        for p in self.repo.list_fixed_cost_payments():
            self.tree_fcp.insert(
                "",
                "end",
                iid=str(p["id"]),
                values=[p["id"], p["fecha"], p["tipo"], p["concepto"], _fmt(p["importe"]), p["medio_pago"], p["estado"], p["nota"]],
            )

        acfg = self.repo.get_accounting_config()
        for k, var in self._acfg_vars.items():
            var.set(f"{acfg[k] * 100:.2f}" if k == "tasa_impuestos" else f"{acfg[k]:.0f}")

        fs = self.repo.get_financial_statements()
        for iid in self.tree_journal.get_children():
            self.tree_journal.delete(iid)
        tot_d = sum(j["debe"] for j in fs["journal"])
        tot_h = sum(j["haber"] for j in fs["journal"])
        self.var_journal_check.set(
            f"PARTIDA DOBLE LIBRO DIARIO:   Total Debe = {_fmt(tot_d)}   |   Total Haber = {_fmt(tot_h)}   |   Diferencia = {_fmt(tot_d - tot_h, 2)}"
        )
        for j in fs["journal"]:
            self.tree_journal.insert(
                "",
                "end",
                values=[j["cuenta"], _fmt(j["debe"], 2) if j["debe"] else "", _fmt(j["haber"], 2) if j["haber"] else "", j["concepto"]],
            )


class EstadosFinancierosTab(ttk.Frame):
    """3 Financial Statements (Income Statement, Cash Flow, Balance Sheet) + Executive KPI Dashboard."""

    def __init__(self, parent: tk.Misc, repo: CostingRepository, get_lang: Callable[[], str] = lambda: "es") -> None:
        super().__init__(parent)
        self.repo = repo
        self.get_lang = get_lang
        self._build_ui()

    def _build_ui(self) -> None:
        lang = self.get_lang()
        top = tk.Frame(self, bg=PANEL, padx=10, pady=6)
        top.pack(fill="x")

        self.var_from = tk.StringVar(value="")
        self.var_to = tk.StringVar(value="")
        self.lbl_fs_filter = tk.Label(top, text=tr(lang, "fs_lbl_filter"), bg=PANEL, fg=TEXT, font=("Segoe UI", 8, "bold"))
        self.lbl_fs_filter.pack(side="left", padx=(0, 4))
        ttk.Entry(top, textvariable=self.var_from, width=11).pack(side="left", padx=(0, 8))
        self.lbl_fs_to = tk.Label(top, text=tr(lang, "fs_lbl_to"), bg=PANEL, fg=TEXT, font=("Segoe UI", 8, "bold"))
        self.lbl_fs_to.pack(side="left", padx=(0, 4))
        ttk.Entry(top, textvariable=self.var_to, width=11).pack(side="left", padx=(0, 8))
        self.btn_fs_apply = ttk.Button(top, text=tr(lang, "fs_btn_apply"), style="Accent.TButton", command=self.refresh)
        self.btn_fs_apply.pack(side="left", padx=3)
        self.btn_fs_all = ttk.Button(top, text=tr(lang, "fs_btn_all"), style="Ghost.TButton", command=self._clear_filter)
        self.btn_fs_all.pack(side="left", padx=3)

        self.var_bal_badge = tk.StringVar()
        self.lbl_bal_badge = tk.Label(top, textvariable=self.var_bal_badge, bg=OK, fg="#052E16", font=("Segoe UI", 8, "bold"), padx=8, pady=3)
        self.lbl_bal_badge.pack(side="right")

        self.kpi_row = ttk.Frame(self)
        self.kpi_row.pack(fill="x", padx=6, pady=(6, 4))
        for i in range(6):
            self.kpi_row.columnconfigure(i, weight=1, uniform="fkpi")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        body.columnconfigure(0, weight=5)
        body.columnconfigure(1, weight=6)
        body.rowconfigure(0, weight=1)

        # Left: 3 Financial Statements Tabs
        self.st_nb = ttk.Notebook(body)
        self.st_nb.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        t_er = ttk.Frame(self.st_nb)
        t_cf = ttk.Frame(self.st_nb)
        t_bs = ttk.Frame(self.st_nb)
        for fr, ttl in zip((t_er, t_cf, t_bs), tr(lang, "fs_subtabs")):
            self.st_nb.add(fr, text=f" {ttl} ")

        self.tree_er = self._make_statement_tree(t_er, ["Concepto P&L", "Importe ($)", "% Ventas"])
        self.tree_cf = self._make_statement_tree(t_cf, ["Concepto Flujo de Caja", "Importe ($)", "Observacion"])
        self.tree_bs = self._make_statement_tree(t_bs, ["Cuenta Balance General", "Saldo ($)", "% Activos"])

        # Right: 2x2 KPI Charts Dashboard
        self.chart_wrap = ttk.Frame(body)
        self.chart_wrap.grid(row=0, column=1, sticky="nsew")

    def _make_statement_tree(self, parent: ttk.Frame, cols: list[str]) -> ttk.Treeview:
        trv = ttk.Treeview(parent, columns=cols, show="headings", height=18)
        trv.heading(cols[0], text=cols[0], anchor="w")
        trv.column(cols[0], width=230, anchor="w")
        trv.heading(cols[1], text=cols[1], anchor="e")
        trv.column(cols[1], width=130, anchor="e")
        trv.heading(cols[2], text=cols[2], anchor="e")
        trv.column(cols[2], width=105, anchor="e")
        trv.tag_configure("sec", background=SECTION_BG, foreground="#FFFFFF")
        trv.tag_configure("tot", background="#1B2E4B", foreground=CYAN)
        trv.pack(fill="both", expand=True, padx=4, pady=4)
        return trv

    def _clear_filter(self) -> None:
        self.var_from.set("")
        self.var_to.set("")
        self.refresh()

    def apply_language(self, lang: str) -> None:
        for idx, ttl in enumerate(tr(lang, "acc_subtabs")):
            self.sub_nb.tab(idx, text=f"  {ttl}  ")
        self.chk_v_kardex.configure(text=tr(lang, "acc_chk_kardex"))
        self.btn_v_save.configure(text=tr(lang, "acc_btn_sale"))
        self.btn_v_del.configure(text=tr(lang, "acc_btn_del_sale"))
        self.btn_fcp_save.configure(text=tr(lang, "acc_btn_fcp"))
        self.btn_fcp_post.configure(text=tr(lang, "acc_btn_post_fc"))
        self.btn_fcp_del.configure(text=tr(lang, "acc_btn_del_fcp"))
        self.btn_bal_save.configure(text=tr(lang, "acc_btn_bal"))
        self.refresh()

    def refresh(self) -> None:
        df = self.var_from.get().strip() or None
        dt = self.var_to.get().strip() or None
        fs = self.repo.get_financial_statements(date_from=df, date_to=dt)

        er = fs["income_statement"]
        cf = fs["cash_flow"]
        bs = fs["balance_sheet"]
        k = fs["kpis"]

        diff = abs(bs["sumas_iguales"])
        if diff < 0.01:
            self.var_bal_badge.set(f"BALANCE CUADRADO (Diff: {_fmt(diff, 2)})")
            self.lbl_bal_badge.configure(bg=OK, fg="#052E16")
        else:
            self.var_bal_badge.set(f"DESCUADRE: {_fmt(diff, 2)}")
            self.lbl_bal_badge.configure(bg=ERR, fg="#FFFFFF")

        # 6 KPI Cards
        lang = self.get_lang()
        k_t = tr(lang, "fs_kpis")
        for w in self.kpi_row.winfo_children():
            w.destroy()
        rc_txt = f"{k['razon_corriente']:.2f}x" if k["razon_corriente"] is not None else "N/A"
        cards = [
            (k_t[0], _fmt(er["ventas_netas"]), f"Orders: {k['orders_count']} | Avg: {_fmt(k['avg_ticket'])}", ACCENT),
            (k_t[1], _pct(er["margen_bruto"]), f"EBITDA: {_fmt(er['ebitda'])} ({_pct(er['margen_ebitda'])})", OK if er["ebitda"] >= 0 else ERR),
            (k_t[2], _fmt(er["utilidad_neta"]), f"Net %: {_pct(er['margen_neto'])}", OK if er["utilidad_neta"] >= 0 else ERR),
            (k_t[3], _fmt(cf["saldo_final_efectivo"]), f"Net CF: {_fmt(cf['flujo_neto'])}", CYAN),
            (k_t[4], _fmt(bs["inventarios_kardex"]), f"NWC: {_fmt(k['capital_trabajo_neto'])}", WARN),
            (k_t[5], f"CR: {rc_txt}", f"ROE: {_pct(k['roe'])} | ROA: {_pct(k['roa'])}", OK if k["roe"] >= 0 else ERR),
        ]
        for idx, (lbl, val, sub, col) in enumerate(cards):
            c = tk.Frame(self.kpi_row, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            c.grid(row=0, column=idx, sticky="nsew", padx=3, pady=2)
            tk.Frame(c, bg=col, height=3).pack(fill="x")
            b = tk.Frame(c, bg=CARD, padx=7, pady=6)
            b.pack(fill="both", expand=True)
            tk.Label(b, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=val, bg=CARD, fg=TEXT, font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=sub, bg=CARD, fg=col, font=("Segoe UI", 8), anchor="w").pack(fill="x")

        # 1. Estado de Resultados
        for trv in (self.tree_er, self.tree_cf, self.tree_bs):
            for iid in trv.get_children():
                trv.delete(iid)

        v_net = er["ventas_netas"]
        er_rows = [
            ("Ventas Brutas", er["ventas_brutas"], ""),
            ("(-) Descuentos", -er["descuentos"], ""),
            ("= VENTAS NETAS", er["ventas_netas"], "tot"),
            ("(-) Costo de Ventas (Kardex CPP)", -er["costo_ventas"], ""),
            ("= UTILIDAD BRUTA", er["utilidad_bruta"], "tot"),
            ("(-) Costos Fijos & Nomina", -er["gastos_fijos"], ""),
            ("= EBITDA", er["ebitda"], "tot"),
            ("(-) Depreciacion PPE", -er["depreciacion"], ""),
            ("= UTILIDAD OPERATIVA (EBIT)", er["ebit"], "tot"),
            ("(-) Impuesto Renta Estimado", -er["impuestos"], ""),
            ("= UTILIDAD NETA DEL PERIODO", er["utilidad_neta"], "sec"),
        ]
        for lbl, val, tag in er_rows:
            p = _pct(val / v_net) if v_net > 0 else "0.00%"
            self.tree_er.insert("", "end", values=[lbl, _fmt(val), p], tags=(tag,) if tag else ())

        # 2. Flujo de Caja
        cf_rows = [
            ("SALDO INICIAL DE EFECTIVO", cf["saldo_inicial_efectivo"], "Caja + Banco Inicial", "sec"),
            ("(+) Cobros Ventas Efectivo", cf["ventas_efectivo"], "Caja", ""),
            ("(+) Cobros Ventas Nequi / Banco", cf["ventas_banco"], "Bancos", ""),
            ("= TOTAL ENTRADAS EFECTIVO", cf["entradas_totales"], "Ventas Contado", "tot"),
            ("(-) Salidas Compras de Insumos", -cf["salidas_compras"], "Compras + Fletes", ""),
            ("(-) Salidas Pago Costos Fijos", -cf["salidas_gastos"], "Gastos Pagados", ""),
            ("= FLUJO NETO DEL PERIODO", cf["flujo_neto"], "Entradas - Salidas", "tot"),
            ("Saldo Final en Caja (Efectivo)", cf["saldo_caja_fin"], "Efectivo", ""),
            ("Saldo Final en Bancos / Nequi", cf["saldo_banco_fin"], "Digital", ""),
            ("= SALDO FINAL EFECTIVO TOTAL", cf["saldo_final_efectivo"], "Cuadrado con Balance", "sec"),
        ]
        for lbl, val, obs, tag in cf_rows:
            self.tree_cf.insert("", "end", values=[lbl, _fmt(val), obs], tags=(tag,) if tag else ())

        # 3. Balance General
        tot_a = bs["activos_totales"]
        bs_rows = [
            ("ACTIVO CORRIENTE", bs["activos_corrientes"], "sec"),
            ("  Efectivo y Equivalentes", bs["efectivo"], ""),
            ("  Inventarios (Kardex CPP)", bs["inventarios_kardex"], ""),
            ("  Cuentas por Cobrar (Clientes)", bs["cuentas_por_cobrar"], ""),
            ("ACTIVO NO CORRIENTE", bs["activos_no_corrientes"], "sec"),
            ("  Equipos / PPE Bruto", bs["ppe_bruto"], ""),
            ("  (-) Depreciacion Acumulada", -bs["depreciacion_acumulada"], ""),
            ("TOTAL ACTIVOS", bs["activos_totales"], "tot"),
            ("PASIVO TOTAL", bs["pasivos_totales"], "sec"),
            ("  Proveedores por Pagar", bs["proveedores_por_pagar"], ""),
            ("  Costos Fijos por Pagar", bs["gastos_por_pagar"], ""),
            ("  Impuestos por Pagar", bs["impuestos_por_pagar"], ""),
            ("  Obligaciones Financieras", bs["obligaciones_financieras"], ""),
            ("PATRIMONIO TOTAL", bs["patrimonio_total"], "sec"),
            ("  Capital Social / Aporte Inicial", bs["capital_social"], ""),
            ("  Utilidad del Ejercicio", bs["utilidad_ejercicio"], ""),
            ("TOTAL PASIVO + PATRIMONIO", bs["pasivo_mas_patrimonio"], "tot"),
            ("SUMAS IGUALES (Diferencia)", bs["sumas_iguales"], "tot"),
        ]
        for lbl, val, tag in bs_rows:
            p = _pct(val / tot_a) if tot_a > 0 else "0.00%"
            self.tree_bs.insert("", "end", values=[lbl, _fmt(val), p], tags=(tag,) if tag else ())

        # 4 Charts KPI Dashboard
        for w in self.chart_wrap.winfo_children():
            w.destroy()
        fig = Figure(figsize=(6.8, 5.2), dpi=90, facecolor=BG)
        fig.subplots_adjust(hspace=0.45, wspace=0.30, left=0.11, right=0.96, top=0.92, bottom=0.12)

        def _ax(pos: int, title: str):
            a = fig.add_subplot(2, 2, pos)
            a.set_facecolor(CARD)
            a.tick_params(colors=TEXT, labelsize=7.5)
            for sp in a.spines.values():
                sp.set_color(BORDER)
            a.set_title(title, color=TEXT, fontsize=9, fontweight="bold")
            a.grid(True, linestyle="--", alpha=0.20, color=MUTED)
            return a

        ch_t = tr(lang, "fs_charts")
        # 1. P&L
        ax1 = _ax(1, ch_t[0])
        lbl1 = ["Sales", "Gross", "EBITDA", "Net"]
        val1 = [er["ventas_netas"] / 1e6, er["utilidad_bruta"] / 1e6, er["ebitda"] / 1e6, er["utilidad_neta"] / 1e6]
        cols1 = [ACCENT, CYAN, OK if er["ebitda"] >= 0 else WARN, OK if er["utilidad_neta"] >= 0 else ERR]
        ax1.bar(lbl1, val1, color=cols1, width=0.52)
        ax1.axhline(0, color=MUTED, lw=0.8)

        # 2. Flujo de Caja
        ax2 = _ax(2, ch_t[1])
        lbl2 = ["Open", "In", "Out", "Close"]
        val2 = [cf["saldo_inicial_efectivo"] / 1e6, cf["entradas_totales"] / 1e6, -cf["salidas_totales"] / 1e6, cf["saldo_final_efectivo"] / 1e6]
        ax2.bar(lbl2, val2, color=[MUTED, OK, ERR, CYAN], width=0.52)
        ax2.axhline(0, color=MUTED, lw=0.8)

        # 3. Balance General
        ax3 = _ax(3, ch_t[2])
        ax3.bar(["Assets", "Liab.", "Equity"], [bs["activos_totales"] / 1e6, bs["pasivos_totales"] / 1e6, bs["patrimonio_total"] / 1e6], color=[ACCENT, ERR, OK], width=0.5)

        # 4. Top Productos por Ingreso
        ax4 = _ax(4, ch_t[3])
        top_p = fs["sales_by_product"][:6]
        if top_p:
            ax4.barh([p[0][:18] for p in top_p], [p[1] / 1e6 for p in top_p], color=WARN, height=0.55)
            ax4.invert_yaxis()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_wrap)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def apply_language(self, lang: str) -> None:
        self.lbl_fs_filter.configure(text=tr(lang, "fs_lbl_filter"))
        self.lbl_fs_to.configure(text=tr(lang, "fs_lbl_to"))
        self.btn_fs_apply.configure(text=tr(lang, "fs_btn_apply"))
        self.btn_fs_all.configure(text=tr(lang, "fs_btn_all"))
        for idx, ttl in enumerate(tr(lang, "fs_subtabs")):
            self.st_nb.tab(idx, text=f" {ttl} ")
        self.refresh()
