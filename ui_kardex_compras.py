# -*- coding: utf-8 -*-
"""Purchases Book & Weighted Average Kardex (Promedio Ponderado) tab."""

from __future__ import annotations

from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from engine.accounting import PAYMENT_METHODS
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


def _fmt(v: float, dec: int = 2) -> str:
    return f"$ {v:,.{dec}f}"


def _pct(v: float) -> str:
    return f"{v * 100:,.2f}%"


class KardexComprasTab(ttk.Frame):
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

        self._build_ui()

    def _build_ui(self) -> None:
        # KPI Strip
        self.kpi_row = ttk.Frame(self)
        self.kpi_row.pack(fill="x", padx=6, pady=(6, 4))
        for i in range(5):
            self.kpi_row.columnconfigure(i, weight=1, uniform="kkpi")

        # Registration Form
        form = tk.Frame(self, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        form.pack(fill="x", padx=6, pady=(0, 6))

        r1 = tk.Frame(form, bg=CARD)
        r1.pack(fill="x", pady=(0, 4))

        self.var_fecha = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.var_mtype = tk.StringVar(value="ENT - Compra")
        self.var_supply = tk.StringVar()
        self.var_prov = tk.StringVar(value="exito")
        self.var_doc = tk.StringVar(value="FC-001")
        self.var_qty = tk.StringVar(value="1000")
        self.var_comp = tk.StringVar(value="0")
        self.var_flete = tk.StringVar(value="0")
        self.var_mp = tk.StringVar(value="banco")

        for lbl, w in [
            ("Fecha:", ttk.Entry(r1, textvariable=self.var_fecha, width=11)),
            ("Tipo:", ttk.Combobox(r1, textvariable=self.var_mtype, values=["ENT - Compra", "SAL - Baja/Merma"], state="readonly", width=15)),
            ("Insumo:", self._make_supply_combo(r1)),
            ("Proveedor:", self._make_prov_combo(r1)),
            ("Doc:", ttk.Entry(r1, textvariable=self.var_doc, width=10)),
        ]:
            tk.Label(r1, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 6))

        r2 = tk.Frame(form, bg=CARD)
        r2.pack(fill="x")
        for lbl, w in [
            ("Cantidad:", ttk.Entry(r2, textvariable=self.var_qty, width=10)),
            ("Compra ($):", ttk.Entry(r2, textvariable=self.var_comp, width=12)),
            ("Fletes ($):", ttk.Entry(r2, textvariable=self.var_flete, width=10)),
            ("Medio Pago:", ttk.Combobox(r2, textvariable=self.var_mp, values=PAYMENT_METHODS, state="readonly", width=12)),
        ]:
            tk.Label(r2, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 2))
            w.pack(side="left", padx=(0, 8))

        lang = self.get_lang()
        self.btn_k_sync = ttk.Button(r2, text=tr(lang, "k_btn_sync"), style="Warn.TButton", command=self._sync_cpp_to_catalog)
        self.btn_k_sync.pack(side="right", padx=3)
        self.btn_k_reg = ttk.Button(r2, text=tr(lang, "k_btn_reg"), style="Success.TButton", command=self._save_movement)
        self.btn_k_reg.pack(side="right", padx=3)

        # Sub-notebook
        self.sub_nb = ttk.Notebook(self)
        self.sub_nb.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        self.tab_kardex = ttk.Frame(self.sub_nb)
        self.tab_libro = ttk.Frame(self.sub_nb)
        self.tab_prov = ttk.Frame(self.sub_nb)
        for fr, ttl in zip((self.tab_kardex, self.tab_libro, self.tab_prov), tr(lang, "k_subtabs")):
            self.sub_nb.add(fr, text=f"  {ttl}  ")

        # Tab 1: Kardex Detail
        k_top = ttk.Frame(self.tab_kardex, style="Panel.TFrame", padding=(10, 6))
        k_top.pack(fill="x")
        tk.Label(k_top, text="Insumo:", bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 6))
        self.var_k_sup = tk.StringVar()
        self.cb_k_sup = ttk.Combobox(k_top, textvariable=self.var_k_sup, state="readonly", width=30)
        self.cb_k_sup.pack(side="left", padx=(0, 12))
        self.cb_k_sup.bind("<<ComboboxSelected>>", lambda _e: self._render_kardex_detail())

        self.var_k_summary = tk.StringVar()
        tk.Label(k_top, textvariable=self.var_k_summary, bg=PANEL, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(side="left", fill="x", expand=True)

        k_cols = ["fecha", "tipo", "doc", "prov", "iq", "iu", "it", "oq", "ou", "ot", "sq", "cpp", "sv", "al"]
        self.tree_kardex = ttk.Treeview(self.tab_kardex, columns=k_cols, show="headings", height=16)
        for cid, txt, w, anc in [
            ("fecha", "Fecha", 85, "center"),
            ("tipo", "Mov", 45, "center"),
            ("doc", "Doc.", 75, "center"),
            ("prov", "Proveedor / Ref", 115, "w"),
            ("iq", "Ent. Cant", 78, "e"),
            ("iu", "Ent. C.U.", 78, "e"),
            ("it", "Ent. Total", 90, "e"),
            ("oq", "Sal. Cant", 78, "e"),
            ("ou", "Sal. CPP", 78, "e"),
            ("ot", "Sal. Total", 90, "e"),
            ("sq", "Saldo Cant", 85, "e"),
            ("cpp", "CPP Vigente", 85, "e"),
            ("sv", "Saldo Valor", 95, "e"),
            ("al", "Alerta", 115, "w"),
        ]:
            self.tree_kardex.heading(cid, text=txt, anchor=anc)
            self.tree_kardex.column(cid, width=w, anchor=anc)
        self.tree_kardex.pack(fill="both", expand=True, padx=4, pady=4)

        # Tab 2: Summary Inventory + Purchases Book
        paned = tk.PanedWindow(self.tab_libro, orient="vertical", bg=BG, sashwidth=6)
        paned.pack(fill="both", expand=True)
        top_p = ttk.Frame(paned)
        bot_p = ttk.Frame(paned)
        paned.add(top_p, minsize=180)
        paned.add(bot_p, minsize=200)

        self.tree_inv_sum = ttk.Treeview(
            top_p,
            columns=["sup", "cat", "unid", "stk", "cpp", "cat_c", "val", "comp", "cons", "al"],
            show="headings",
            height=7,
        )
        for cid, txt, w, anc in [
            ("sup", "Insumo", 200, "w"),
            ("cat", "Cat.", 50, "center"),
            ("unid", "Unidad", 75, "w"),
            ("stk", "Stock Actual", 95, "e"),
            ("cpp", "CPP Kardex", 95, "e"),
            ("cat_c", "Costo Catalogo", 100, "e"),
            ("val", "Valor Inventario", 115, "e"),
            ("comp", "Total Comprado", 115, "e"),
            ("cons", "Total Consumido", 115, "e"),
            ("al", "Faltantes", 75, "center"),
        ]:
            self.tree_inv_sum.heading(cid, text=txt, anchor=anc)
            self.tree_inv_sum.column(cid, width=w, anchor=anc)
        self.tree_inv_sum.pack(fill="both", expand=True, padx=4, pady=4)

        p_hdr = ttk.Frame(bot_p, style="Panel.TFrame", padding=(8, 4))
        p_hdr.pack(fill="x")
        ttk.Label(p_hdr, text="Libro de Compras y Movimientos", style="PanelText.TLabel").pack(side="left")
        ttk.Button(p_hdr, text="🗑️ Eliminar Movimiento", style="Danger.TButton", command=self._delete_selected_movement).pack(side="right")

        self.tree_purchases = ttk.Treeview(
            bot_p,
            columns=["id", "fecha", "mov", "sup", "prov", "doc", "qty", "comp", "flete", "tot", "mp"],
            show="headings",
            height=8,
        )
        for cid, txt, w, anc in [
            ("id", "#", 45, "center"),
            ("fecha", "Fecha", 90, "center"),
            ("mov", "Mov", 50, "center"),
            ("sup", "Insumo", 190, "w"),
            ("prov", "Proveedor / Ref", 140, "w"),
            ("doc", "Doc.", 85, "center"),
            ("qty", "Cantidad", 90, "e"),
            ("comp", "Compra ($)", 100, "e"),
            ("flete", "Fletes ($)", 85, "e"),
            ("tot", "Total ($)", 105, "e"),
            ("mp", "Pago", 85, "center"),
        ]:
            self.tree_purchases.heading(cid, text=txt, anchor=anc)
            self.tree_purchases.column(cid, width=w, anchor=anc)
        self.tree_purchases.pack(fill="both", expand=True, padx=4, pady=4)

        # Tab 3: Suppliers Breakdown
        self.prov_wrap = ttk.Frame(self.tab_prov)
        self.prov_wrap.pack(fill="both", expand=True, padx=4, pady=4)
        self.prov_wrap.columnconfigure(0, weight=1)
        self.prov_wrap.columnconfigure(1, weight=1)
        self.prov_wrap.rowconfigure(0, weight=1)

        self.tree_prov = ttk.Treeview(self.prov_wrap, columns=["prov", "cnt", "flete", "imp", "pct"], show="headings", height=15)
        for cid, txt, w, anc in [
            ("prov", "Proveedor", 190, "w"),
            ("cnt", "# Compras", 80, "center"),
            ("flete", "Fletes", 95, "e"),
            ("imp", "Total Comprado ($)", 130, "e"),
            ("pct", "% Part.", 80, "e"),
        ]:
            self.tree_prov.heading(cid, text=txt, anchor=anc)
            self.tree_prov.column(cid, width=w, anchor=anc)
        self.tree_prov.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.prov_chart_frame = ttk.Frame(self.prov_wrap)
        self.prov_chart_frame.grid(row=0, column=1, sticky="nsew")

    def _make_supply_combo(self, parent: tk.Misc) -> ttk.Combobox:
        self.cb_sup = ttk.Combobox(parent, textvariable=self.var_supply, state="readonly", width=24)
        return self.cb_sup

    def _make_prov_combo(self, parent: tk.Misc) -> ttk.Combobox:
        self.cb_prov = ttk.Combobox(parent, textvariable=self.var_prov, width=18)
        return self.cb_prov

    def _save_movement(self) -> None:
        sup_name = self.var_supply.get().strip()
        if not sup_name:
            messagebox.showwarning("Falta insumo", "Selecciona un insumo del catalogo.", parent=self)
            return
        sups = {s["name"]: s for s in self.repo.list_supplies()}
        smeta = sups.get(sup_name, {"category": "ING", "unidad_medida": "Gramos"})
        try:
            qty = float(self.var_qty.get() or 0.0)
            comp = float(self.var_comp.get() or 0.0)
            flete = float(self.var_flete.get() or 0.0)
            if self.var_mtype.get().startswith("ENT"):
                self.repo.record_purchase(
                    fecha=self.var_fecha.get(),
                    supply_name=sup_name,
                    category=smeta["category"],
                    proveedor=self.var_prov.get(),
                    cantidad=qty,
                    compras=comp,
                    fletes=flete,
                    medio_pago=self.var_mp.get(),
                    unidad_medida=smeta["unidad_medida"],
                    documento=self.var_doc.get(),
                )
            else:
                k = self.repo.get_supply_kardex(sup_name)
                self.repo.record_inventory_adjustment(
                    fecha=self.var_fecha.get(),
                    supply_name=sup_name,
                    category=smeta["category"],
                    mov_type="SAL",
                    cantidad=qty,
                    unit_cost=k["cpp_actual"],
                    unidad_medida=smeta["unidad_medida"],
                    nota=self.var_doc.get(),
                )
            self.on_data_changed()
            self.on_status(f"Movimiento Kardex registrado para {sup_name}.")
        except Exception as exc:
            messagebox.showerror("Error Kardex", str(exc), parent=self)

    def _delete_selected_movement(self) -> None:
        sel = self.tree_purchases.selection()
        if not sel:
            return
        self.repo.delete_inventory_movement(int(sel[0]))
        self.on_data_changed()
        self.on_status("Movimiento eliminado del Kardex.")

    def _sync_cpp_to_catalog(self) -> None:
        cnt = self.repo.sync_supplies_from_kardex_cpp()
        self.on_data_changed()
        self.on_status(f"Costos unitarios sincronizados desde Kardex CPP para {cnt} insumos.")

    def apply_language(self, lang: str) -> None:
        self.btn_k_sync.configure(text=tr(lang, "k_btn_sync"))
        self.btn_k_reg.configure(text=tr(lang, "k_btn_reg"))
        for idx, ttl in enumerate(tr(lang, "k_subtabs")):
            self.sub_nb.tab(idx, text=f"  {ttl}  ")
        self.refresh()

    def refresh(self) -> None:
        sups = self.repo.list_supplies()
        names = [s["name"] for s in sups]
        self.cb_sup["values"] = names
        self.cb_k_sup["values"] = names
        if names and self.var_supply.get() not in names:
            self.var_supply.set(names[0])
        if names and self.var_k_sup.get() not in names:
            self.var_k_sup.set(names[0])

        self._ksum = self.repo.get_kardex_summary()
        prov_names = [p["proveedor"] for p in self._ksum["suppliers"]] or ["exito", "olimpica", "fazenda", "makro"]
        self.cb_prov["values"] = prov_names

        # KPI Cards
        lang = self.get_lang()
        for w in self.kpi_row.winfo_children():
            w.destroy()
        k_t = tr(lang, "k_kpis")
        kpis = [
            (k_t[0], _fmt(self._ksum["total_inventory_value"], 0), f"Items: {len(self._ksum['summary_rows'])}", OK),
            (k_t[1], _fmt(self._ksum["total_purchases_val"], 0), f"Cash: {_fmt(self._ksum['total_purchases_cash'], 0)}", ACCENT),
            (k_t[2], _fmt(self._ksum["total_fletes"], 0), f"Credit: {_fmt(self._ksum['total_purchases_credit'], 0)}", WARN),
            (k_t[3], _fmt(self._ksum["total_cogs_kardex"], 0), "CPP / WAVG", CYAN),
            (k_t[4], f"{len(self._ksum['suppliers'])}", f"Top: {self._ksum['suppliers'][0]['proveedor']}" if self._ksum["suppliers"] else "-", ACCENT),
        ]
        for idx, (lbl, val, sub, col) in enumerate(kpis):
            c = tk.Frame(self.kpi_row, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            c.grid(row=0, column=idx, sticky="nsew", padx=3, pady=2)
            tk.Frame(c, bg=col, height=3).pack(fill="x")
            b = tk.Frame(c, bg=CARD, padx=8, pady=6)
            b.pack(fill="both", expand=True)
            tk.Label(b, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=val, bg=CARD, fg=TEXT, font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=sub, bg=CARD, fg=col, font=("Segoe UI", 8), anchor="w").pack(fill="x")

        self._render_kardex_detail()

        for iid in self.tree_inv_sum.get_children():
            self.tree_inv_sum.delete(iid)
        for r in self._ksum["summary_rows"]:
            self.tree_inv_sum.insert(
                "",
                "end",
                values=[
                    r["supply_name"],
                    r["category"],
                    r["unidad_medida"],
                    f"{r['stock_actual']:,.2f}",
                    _fmt(r["cpp_actual"]),
                    _fmt(r["costo_catalogo"]),
                    _fmt(r["valor_inventario"], 0),
                    _fmt(r["total_comprado"], 0),
                    _fmt(r["total_consumido"], 0),
                    f"{r['shortage_events']}" if r["shortage_events"] else "OK",
                ],
            )

        for iid in self.tree_purchases.get_children():
            self.tree_purchases.delete(iid)
        for m in self.repo.list_inventory_movements():
            tot = float(m["compras"]) + float(m["fletes"])
            self.tree_purchases.insert(
                "",
                "end",
                iid=str(m["id"]),
                values=[
                    m["id"],
                    m["fecha"],
                    m["mov_type"],
                    m["supply_name"],
                    m["proveedor"],
                    m["documento"],
                    f"{m['cantidad']:,.2f}",
                    _fmt(m["compras"], 0),
                    _fmt(m["fletes"], 0),
                    _fmt(tot, 0),
                    m["medio_pago"],
                ],
            )

        # Suppliers table + chart
        for iid in self.tree_prov.get_children():
            self.tree_prov.delete(iid)
        for p in self._ksum["suppliers"]:
            self.tree_prov.insert(
                "",
                "end",
                values=[p["proveedor"], p["compras_count"], _fmt(p["fletes"], 0), _fmt(p["importe"], 0), _pct(p["distribucion"])],
            )

        for w in self.prov_chart_frame.winfo_children():
            w.destroy()
        fig = Figure(figsize=(5.5, 3.8), dpi=92, facecolor=BG)
        fig.subplots_adjust(left=0.25, right=0.95, top=0.88, bottom=0.12)
        ax = fig.add_subplot(1, 1, 1)
        ax.set_facecolor(CARD)
        ax.tick_params(colors=TEXT, labelsize=8)
        for sp in ax.spines.values():
            sp.set_color(BORDER)
        top_prov = self._ksum["suppliers"][:10]
        if top_prov:
            ax.barh([x["proveedor"] for x in top_prov], [x["importe"] for x in top_prov], color=ACCENT, height=0.6)
            ax.invert_yaxis()
        ax.set_title(tr(lang, "k_ch_prov"), color=TEXT, fontsize=10, fontweight="bold")
        canvas = FigureCanvasTkAgg(fig, master=self.prov_chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _render_kardex_detail(self) -> None:
        name = self.var_k_sup.get().strip()
        for iid in self.tree_kardex.get_children():
            self.tree_kardex.delete(iid)
        if not name or not hasattr(self, "_ksum"):
            return
        kd = self._ksum["by_supply"].get(name) or self.repo.get_supply_kardex(name)
        self.var_k_summary.set(
            f"Stock Actual: {kd['stock_actual']:,.2f}   |   CPP Vigente: {_fmt(kd['cpp_actual'])}   |   "
            f"Valor Inventario: {_fmt(kd['valor_inventario'], 0)}   |   Alertas sin stock: {kd['shortage_events']}"
        )
        for row in kd["ledger"]:
            self.tree_kardex.insert(
                "",
                "end",
                values=[
                    row["fecha"],
                    row["mov_type"],
                    row["documento"],
                    row["proveedor"],
                    f"{row['in_qty']:,.2f}" if row["in_qty"] else "",
                    _fmt(row["in_unit"]) if row["in_qty"] else "",
                    _fmt(row["in_total"], 0) if row["in_qty"] else "",
                    f"{row['out_qty']:,.2f}" if row["out_qty"] else "",
                    _fmt(row["out_unit"]) if row["out_qty"] else "",
                    _fmt(row["out_total"], 0) if row["out_qty"] else "",
                    f"{row['saldo_cant']:,.2f}",
                    _fmt(row["cpp"]),
                    _fmt(row["saldo_valor"], 0),
                    row["alert"],
                ],
            )
