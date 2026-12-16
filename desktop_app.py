# -*- coding: utf-8 -*-
"""Calculadora de Costos y Presupuestos Pro — Native Desktop App (Tkinter + Pillow + Matplotlib)."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from PIL import Image, ImageOps, ImageTk

from engine.costing import (
    ELEMENT_CODES,
    ELEMENT_LABELS,
    FIXED_COST_TYPES,
    FREQUENCIES,
    PRODUCT_CATEGORIES,
    calc_labor_hourly_rate,
    calc_monthly_fixed_cost,
    calc_prestacional_factor,
    calc_product_costing,
    calc_sales_budget_and_breakeven,
    calc_supply_unit_prices,
    calc_workdays_summary,
)
from engine.i18n import UI_LANGUAGES, load_ui_lang_pref, save_ui_lang_pref, tr
from engine.storage import CostingRepository
from ui_contable_estados import EstadosFinancierosTab, SistemaContableTab
from ui_escenarios_cvu import EscenariosCvuTab
from ui_kardex_compras import KardexComprasTab

BASE_DIR = Path(__file__).resolve().parent

# Corporate Dark Theme (aligned with Menu Maestro Pro)
BG = "#0F172A"
PANEL = "#111827"
CARD = "#1F2937"
CARD_HI = "#273449"
ROW_ALT = "#162033"
TEXT = "#E5E7EB"
MUTED = "#9CA3AF"
ACCENT = "#2563EB"
OK = "#10B981"
WARN = "#F59E0B"
ERR = "#EF4444"
CYAN = "#38BDF8"
BORDER = "#334155"
SECTION_BG = "#1E3A5F"

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Yu Gothic", "Segoe UI", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False

IMAGE_FILETYPES = [("Imagenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")]


def fmt_money(v: float, decimals: int = 2) -> str:
    return f"$ {v:,.{decimals}f}"


def fmt_pct(v: float) -> str:
    return f"{v * 100:,.2f}%"


def style_mpl_ax(ax, title: str = "") -> None:
    ax.set_facecolor(CARD)
    ax.tick_params(colors=TEXT, labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(BORDER)
    ax.xaxis.label.set_color(TEXT)
    ax.yaxis.label.set_color(TEXT)
    if title:
        ax.set_title(title, color=TEXT, fontsize=10, fontweight="bold", pad=8)
    ax.grid(True, linestyle="--", alpha=0.22, color=MUTED)


def load_tk_image(path: Path | None, size: tuple[int, int]) -> ImageTk.PhotoImage | None:
    if not path or not path.is_file():
        return None
    try:
        with Image.open(path) as img:
            img_conv = img.convert("RGBA")
            fitted = ImageOps.contain(img_conv, size, Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(fitted)
    except Exception:
        return None


class ScrollableFrame(ttk.Frame):
    def __init__(self, parent: tk.Misc, bg: str = BG) -> None:
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")

        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)

    def _bind_wheel(self, _e=None) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)

    def _unbind_wheel(self, _e=None) -> None:
        self.canvas.unbind_all("<MouseWheel>")

    def _on_wheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class CostosApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.repo = CostingRepository(BASE_DIR)
        self.cfg = self.repo.get_config()
        self.ui_lang_name_var = tk.StringVar(value=load_ui_lang_pref(BASE_DIR))

        self.title(tr(self._lang(), "win_title"))
        self.geometry("1460x900")
        self.minsize(1240, 760)
        self.configure(bg=BG)

        self.status_var = tk.StringVar(value="SQLite / Ready")
        self.biz_name_var = tk.StringVar(value=self.cfg["business_name"])
        self.pricing_mode_var = tk.StringVar(value=self._mode_label(self.cfg["pricing_mode"]))
        self.workdays_mode_var = tk.StringVar(value=self.cfg["workdays_mode"])

        # Keep PhotoImage refs alive
        self._logo_tk: ImageTk.PhotoImage | None = None
        self._editor_photo_tk: ImageTk.PhotoImage | None = None
        self._catalog_photos_tk: list[ImageTk.PhotoImage] = []

        # Active product editor state
        self.editing_product_id: int | None = None
        self.editing_photo_rel: str | None = None
        self.editing_items: list[dict[str, Any]] = []
        self.editing_planned_qty: float = 100.0

        # Active supply / role / fc selection state
        self.editing_supply_id: int | None = None
        self.editing_role_id: int | None = None
        self.editing_fc_id: int | None = None

        self._setup_styles()
        self._build_header()
        self._build_notebook()
        self._build_footer()

        # Load first seeded product into calculator editor
        prods = self.repo.list_products()
        if prods:
            self._load_product_into_editor(prods[0]["id"])
        self.refresh_all()

    def _lang(self) -> str:
        return UI_LANGUAGES.get(self.ui_lang_name_var.get(), "es")

    def _mode_label(self, mode: str) -> str:
        modes = tr(self._lang(), "price_modes")
        return modes[0] if mode == "margin" else modes[1]

    @staticmethod
    def _mode_code(label: str) -> str:
        return "markup" if "Markup" in label or "coste" in label or "custo" in label or "coût" in label or "Aufschlag" in label or "ricarico" in label or "原価" in label or "加价" in label else "margin"

    def _setup_styles(self) -> None:
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 9))
        st.configure("TFrame", background=BG)
        st.configure("Panel.TFrame", background=PANEL)
        st.configure("Card.TFrame", background=CARD)
        st.configure("Header.TFrame", background=PANEL)
        st.configure("Title.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 14, "bold"))
        st.configure("Subtitle.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        st.configure("PanelText.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 9, "bold"))
        st.configure("GroupTitle.TLabel", background=CARD, foreground=CYAN, font=("Segoe UI", 10, "bold"))
        st.configure("FieldLabel.TLabel", background=CARD, foreground=TEXT, font=("Segoe UI", 9))
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=CARD, foreground=MUTED, padding=(12, 7), font=("Segoe UI", 9, "bold"))
        st.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", "#FFFFFF")])
        st.configure("Accent.TButton", background=ACCENT, foreground="#FFFFFF", padding=(10, 5), font=("Segoe UI", 9, "bold"))
        st.map("Accent.TButton", background=[("active", "#1D4ED8")])
        st.configure("Success.TButton", background=OK, foreground="#052E16", padding=(10, 5), font=("Segoe UI", 9, "bold"))
        st.map("Success.TButton", background=[("active", "#059669")])
        st.configure("Warn.TButton", background=WARN, foreground="#1F2937", padding=(10, 5), font=("Segoe UI", 9, "bold"))
        st.configure("Danger.TButton", background=ERR, foreground="#FFFFFF", padding=(10, 5), font=("Segoe UI", 9, "bold"))
        st.configure("Ghost.TButton", background=CARD, foreground=TEXT, padding=(8, 5))
        st.map("Ghost.TButton", background=[("active", CARD_HI)])
        st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, rowheight=24, font=("Segoe UI", 9))
        st.configure("Treeview.Heading", background=SECTION_BG, foreground="#FFFFFF", font=("Segoe UI", 9, "bold"))
        st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#FFFFFF")])
        st.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXT, arrowcolor=TEXT)

    # ------------------------------------------------------------------ Header & Footer
    def _build_header(self) -> None:
        hdr = tk.Frame(self, bg=PANEL, padx=14, pady=10)
        hdr.pack(fill="x")

        # Left: Business Logo + Title
        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", fill="x", expand=True)

        self.logo_box = tk.Frame(left, bg=CARD, highlightbackground=ACCENT, highlightthickness=1, width=64, height=64)
        self.logo_box.pack(side="left", padx=(0, 12))
        self.logo_box.pack_propagate(False)
        self.lbl_logo = tk.Label(
            self.logo_box,
            text="SIN\nLOGO",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 8, "bold"),
            cursor="hand2",
        )
        self.lbl_logo.pack(fill="both", expand=True)
        self.lbl_logo.bind("<Button-1>", lambda _e: self._upload_logo())

        title_col = tk.Frame(left, bg=PANEL)
        title_col.pack(side="left", fill="x")
        self.lbl_biz_title = tk.Label(
            title_col,
            textvariable=self.biz_name_var,
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        )
        self.lbl_biz_title.pack(anchor="w")
        self.lbl_app_sub = tk.Label(
            title_col,
            text=tr(self._lang(), "app_sub"),
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.lbl_app_sub.pack(anchor="w")

        # Right: Controls
        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right")

        lang = self._lang()
        self.btn_logo = ttk.Button(right, text=tr(lang, "btn_logo"), style="Accent.TButton", command=self._upload_logo)
        self.btn_logo.pack(side="left", padx=3)
        self.btn_name = ttk.Button(right, text=tr(lang, "btn_name"), style="Ghost.TButton", command=self._edit_business_name)
        self.btn_name.pack(side="left", padx=3)

        self.lbl_lang = tk.Label(right, text=tr(lang, "lbl_lang"), bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"))
        self.lbl_lang.pack(side="left", padx=(8, 4))
        self.cb_lang = ttk.Combobox(
            right,
            textvariable=self.ui_lang_name_var,
            values=list(UI_LANGUAGES.keys()),
            state="readonly",
            width=12,
        )
        self.cb_lang.pack(side="left", padx=(0, 6))
        self.cb_lang.bind("<<ComboboxSelected>>", lambda _e: self._on_language_changed())

        self.lbl_price_mode = tk.Label(right, text=tr(lang, "lbl_price_mode"), bg=PANEL, fg=MUTED, font=("Segoe UI", 9, "bold"))
        self.lbl_price_mode.pack(side="left", padx=(6, 4))
        self.cb_mode = ttk.Combobox(
            right,
            textvariable=self.pricing_mode_var,
            values=tr(lang, "price_modes"),
            state="readonly",
            width=23,
        )
        self.cb_mode.pack(side="left", padx=(0, 8))
        self.cb_mode.bind("<<ComboboxSelected>>", lambda _e: self._on_pricing_mode_changed())

        self.btn_export = ttk.Button(right, text=tr(lang, "btn_export"), style="Success.TButton", command=self._export_excel)
        self.btn_export.pack(side="left", padx=3)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self._refresh_logo_widget()

    def _build_footer(self) -> None:
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        ft = tk.Frame(self, bg=PANEL, padx=12, pady=5)
        ft.pack(fill="x")
        self.lbl_footer = tk.Label(ft, text=tr(self._lang(), "footer_note"), bg=PANEL, fg=MUTED, font=("Segoe UI", 8))
        self.lbl_footer.pack(side="left")
        tk.Label(ft, textvariable=self.status_var, bg=PANEL, fg=CYAN, font=("Segoe UI", 8, "bold")).pack(side="right")

    def _build_notebook(self) -> None:
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=8)

        self.tab_dash = ttk.Frame(self.nb)
        self.tab_costeo = ttk.Frame(self.nb)
        self.tab_catalog = ttk.Frame(self.nb)
        self.tab_supplies = ttk.Frame(self.nb)
        self.tab_labor = ttk.Frame(self.nb)
        self.tab_fixed = ttk.Frame(self.nb)
        self.tab_kardex = KardexComprasTab(
            self.nb,
            repo=self.repo,
            on_data_changed=self.refresh_all,
            on_status=lambda m: self.status_var.set(m),
            get_lang=self._lang,
        )
        self.tab_escenarios = EscenariosCvuTab(
            self.nb,
            repo=self.repo,
            on_status=lambda m: self.status_var.set(m),
            get_lang=self._lang,
        )
        self.tab_contable = SistemaContableTab(
            self.nb,
            repo=self.repo,
            on_data_changed=self.refresh_all,
            on_status=lambda m: self.status_var.set(m),
            get_lang=self._lang,
        )
        self.tab_estados = EstadosFinancierosTab(self.nb, repo=self.repo, get_lang=self._lang)

        tab_names = tr(self._lang(), "tabs")
        for frame, t_txt in zip(
            [
                self.tab_dash,
                self.tab_costeo,
                self.tab_catalog,
                self.tab_supplies,
                self.tab_labor,
                self.tab_fixed,
                self.tab_kardex,
                self.tab_escenarios,
                self.tab_contable,
                self.tab_estados,
            ],
            tab_names,
        ):
            self.nb.add(frame, text=t_txt)

        self._build_costeo_tab()
        self._build_supplies_tab()
        self._build_labor_tab()
        self._build_fixed_tab()

    # ------------------------------------------------------------------ Business Config Actions
    def _refresh_logo_widget(self) -> None:
        self.cfg = self.repo.get_config()
        logo_p = self.repo.resolve_media_path(self.cfg.get("logo_rel_path"))
        img = load_tk_image(logo_p, (58, 58))
        if img is not None:
            self._logo_tk = img
            self.lbl_logo.configure(image=img, text="")
        else:
            self._logo_tk = None
            self.lbl_logo.configure(image="", text=tr(self._lang(), "no_logo"))

    def _upload_logo(self) -> None:
        path = filedialog.askopenfilename(title="Seleccionar logo del negocio", filetypes=IMAGE_FILETYPES, parent=self)
        if not path:
            return
        try:
            self.repo.save_logo(path)
            self._refresh_logo_widget()
            self.status_var.set("Logo del negocio actualizado y guardado.")
        except Exception as exc:
            messagebox.showerror("Error al cargar logo", str(exc), parent=self)

    def _edit_business_name(self) -> None:
        new_name = simpledialog.askstring(
            "Nombre del Negocio",
            "Escribe el nombre que aparecerá en el encabezado y reportes:",
            initialvalue=self.biz_name_var.get(),
            parent=self,
        )
        if new_name and new_name.strip():
            self.repo.update_config(business_name=new_name.strip())
            self.biz_name_var.set(new_name.strip())
            self.status_var.set("Nombre del negocio actualizado.")

    def _on_pricing_mode_changed(self) -> None:
        code = "markup" if self.cb_mode.current() == 1 else "margin"
        self.repo.update_config(pricing_mode=code)
        self.cfg = self.repo.get_config()
        self.refresh_all()
        self.status_var.set(f"{self.pricing_mode_var.get()}")

    def _on_language_changed(self) -> None:
        lang_name = self.ui_lang_name_var.get()
        save_ui_lang_pref(BASE_DIR, lang_name)
        lang = self._lang()
        self.title(tr(lang, "win_title"))
        self.lbl_app_sub.configure(text=tr(lang, "app_sub"))
        self.btn_logo.configure(text=tr(lang, "btn_logo"))
        self.btn_name.configure(text=tr(lang, "btn_name"))
        self.lbl_lang.configure(text=tr(lang, "lbl_lang"))
        self.lbl_price_mode.configure(text=tr(lang, "lbl_price_mode"))
        self.cb_mode.configure(values=tr(lang, "price_modes"))
        self.pricing_mode_var.set(self._mode_label(self.cfg["pricing_mode"]))
        self.btn_export.configure(text=tr(lang, "btn_export"))
        self.lbl_footer.configure(text=tr(lang, "footer_note"))
        self._refresh_logo_widget()

        for i, t_txt in enumerate(tr(lang, "tabs")):
            self.nb.tab(i, text=t_txt)

        # Tab 2 Costeo static labels
        self.lbl_c_hdr_card.configure(text=tr(lang, "c_hdr_card"))
        self.btn_c_photo.configure(text=tr(lang, "c_btn_photo"))
        self.btn_c_del_photo.configure(text=tr(lang, "c_btn_del_photo"))
        self.lbl_c_name.configure(text=tr(lang, "c_lbl_name"))
        self.lbl_c_cat.configure(text=tr(lang, "c_lbl_cat"))
        self.lbl_c_margin.configure(text=tr(lang, "c_lbl_margin"))
        self.lbl_c_qty.configure(text=tr(lang, "c_lbl_qty"))
        self.lbl_c_pv.configure(text=tr(lang, "c_lbl_pv"))
        self.lbl_c_det.configure(text=tr(lang, "c_lbl_det"))
        self.btn_c_save.configure(text=tr(lang, "c_btn_save"))
        self.btn_c_clear.configure(text=tr(lang, "c_btn_clear"))
        self.lbl_c_hdr_rec.configure(text=tr(lang, "c_hdr_rec"))
        self.lbl_c_elem.configure(text=tr(lang, "c_lbl_elem"))
        self.lbl_c_res.configure(text=tr(lang, "c_lbl_res"))
        self.lbl_c_rqty.configure(text=tr(lang, "c_lbl_rqty"))
        self.lbl_c_dept.configure(text=tr(lang, "c_lbl_dept"))
        self.btn_c_add_rec.configure(text=tr(lang, "c_btn_add_rec"))
        self.btn_c_edit_qty.configure(text=tr(lang, "c_btn_edit_qty"))
        self.btn_c_rm_line.configure(text=tr(lang, "c_btn_rm_line"))
        self._refresh_editor_photo()

        # Tab 4 Supplies static labels
        self.lbl_sup_hdr.configure(text=tr(lang, "sup_hdr"))
        for rb, txt in zip(self.rb_sup_filters, tr(lang, "sup_filters")):
            rb.configure(text=txt)
        self.btn_sup_save.configure(text=tr(lang, "sup_btn_save"))
        self.btn_sup_clear.configure(text=tr(lang, "sup_btn_clear"))
        self.btn_sup_edit.configure(text=tr(lang, "sup_btn_edit"))
        self.btn_sup_del.configure(text=tr(lang, "sup_btn_del"))

        # Tab 5 Labor static labels
        self.lbl_lab_hdr.configure(text=tr(lang, "lab_hdr"))
        self.btn_lab_save.configure(text=tr(lang, "lab_btn_save"))
        self.btn_lab_edit.configure(text=tr(lang, "lab_btn_edit"))
        self.btn_lab_del.configure(text=tr(lang, "lab_btn_del"))

        # Tab 6 Fixed static labels
        self.btn_fc_save.configure(text=tr(lang, "fc_btn_save"))
        self.btn_fc_edit.configure(text=tr(lang, "fc_btn_edit"))
        self.btn_fc_del.configure(text=tr(lang, "fc_btn_del"))
        self.lbl_fc_dist_hdr.configure(text=tr(lang, "fc_dist_hdr"))
        self.lbl_fc_cif_hdr.configure(text=tr(lang, "fc_cif_hdr"))

        # Subtabs 7-10
        self.tab_kardex.apply_language(lang)
        self.tab_escenarios.apply_language(lang)
        self.tab_contable.apply_language(lang)
        self.tab_estados.apply_language(lang)

        self.refresh_all()
        self.status_var.set(f"{lang_name}")

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Exportar reporte completo con fotos a Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
            initialfile="reporte_costos_presupuestos.xlsx",
            parent=self,
        )
        if not path:
            return
        try:
            self.repo.export_excel(path)
            self.status_var.set(f"Excel exportado: {Path(path).name}")
            messagebox.showinfo("Exportacion exitosa", f"Libro Excel guardado con fotos y recetas en:\n{path}", parent=self)
        except Exception as exc:
            messagebox.showerror("Error exportando", str(exc), parent=self)

    def refresh_all(self) -> None:
        self.cfg = self.repo.get_config()
        self._render_dashboard_tab()
        self._refresh_costeo_selectors()
        self._recalc_editor_summary()
        self._render_catalog_and_budget_tab()
        self._refresh_supplies_table()
        self._refresh_labor_view()
        self._refresh_fixed_view()
        self.tab_kardex.refresh()
        self.tab_escenarios.refresh()
        self.tab_contable.refresh()
        self.tab_estados.refresh()

    # ------------------------------------------------------------------ Tab 1: Dashboard
    def _render_dashboard_tab(self) -> None:
        for w in self.tab_dash.winfo_children():
            w.destroy()

        prods = self.repo.list_products()
        fc_sum = self.repo.get_fixed_costs_summary()
        roles = self.repo.list_labor_roles()
        sup_cnt = len(self.repo.list_supplies())

        avg_margin = float(np.mean([p["margen_real_venta"] for p in prods])) if prods else 0.0
        avg_mod_hr = float(np.mean([r["valor_hora_con_factor"] for r in roles])) if roles else 0.0

        budget = calc_sales_budget_and_breakeven(
            [
                {
                    "name": p["name"],
                    "qty_monthly": p["planned_monthly_qty"],
                    "price": p["precio_venta"],
                    "cpt": p["cpt"],
                }
                for p in prods
            ],
            fc_sum["total_mensual"],
        )

        # KPI Cards
        row = ttk.Frame(self.tab_dash)
        row.pack(fill="x", padx=6, pady=(6, 4))
        for i in range(5):
            row.columnconfigure(i, weight=1, uniform="dkpi")

        lang = self._lang()
        be_txt = fmt_money(budget["breakeven_revenue"], 0) if budget["breakeven_revenue"] else "N/D"
        kpis = [
            (tr(lang, "d_kpi_prods"), f"{len(prods)}", f"Insumos / Catalog: {sup_cnt}", ACCENT),
            (tr(lang, "d_kpi_margin"), fmt_pct(avg_margin), f"{self.cfg['pricing_mode'].upper()}", OK if avg_margin >= 0.25 else WARN),
            (tr(lang, "d_kpi_fixed"), fmt_money(fc_sum["total_mensual"], 0), f"BE: {be_txt}/m", WARN),
            (tr(lang, "d_kpi_mod"), fmt_money(avg_mod_hr, 0), f"Factor: {roles[0]['factor_prestacional']:.4f}" if roles else "N/A", CYAN),
            (
                tr(lang, "d_kpi_profit"),
                fmt_money(budget["net_operating_profit"], 0),
                f"Target: {fmt_money(budget['total_revenue'], 0)}",
                OK if budget["net_operating_profit"] >= 0 else ERR,
            ),
        ]
        for idx, (lbl, val, sub, col) in enumerate(kpis):
            c = tk.Frame(row, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            c.grid(row=0, column=idx, sticky="nsew", padx=4, pady=2)
            tk.Frame(c, bg=col, height=4).pack(fill="x")
            b = tk.Frame(c, bg=CARD, padx=10, pady=8)
            b.pack(fill="both", expand=True)
            tk.Label(b, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            tk.Label(b, text=val, bg=CARD, fg=TEXT, font=("Segoe UI", 14, "bold"), anchor="w").pack(fill="x", pady=(2, 1))
            tk.Label(b, text=sub, bg=CARD, fg=col, font=("Segoe UI", 8), anchor="w").pack(fill="x")

        # 2x2 Charts
        fig = Figure(figsize=(11.5, 5.6), dpi=96, facecolor=BG)
        fig.subplots_adjust(hspace=0.40, wspace=0.28, left=0.07, right=0.97, top=0.92, bottom=0.14)

        # 1. Precio vs CPT
        ax1 = fig.add_subplot(2, 2, 1)
        style_mpl_ax(ax1, tr(lang, "d_ch_pv_cpt"))
        if prods:
            names = [p["name"][:18] for p in prods[:8]]
            x = np.arange(len(names))
            w = 0.34
            ax1.bar(x - w / 2, [p["precio_venta"] for p in prods[:8]], width=w, color=OK, label="PV")
            ax1.bar(x + w / 2, [p["cpt"] for p in prods[:8]], width=w, color=ACCENT, label="CPT")
            ax1.set_xticks(x)
            ax1.set_xticklabels(names, rotation=15, ha="right", fontsize=7.5)
            ax1.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        # 2. Distribucion promedio del costo de produccion
        ax2 = fig.add_subplot(2, 2, 2)
        style_mpl_ax(ax2, tr(lang, "d_ch_dist"))
        if prods:
            comp_sums = {c: sum(p["totales"][c] for p in prods) for c in ELEMENT_CODES}
            nz = [(k, v) for k, v in comp_sums.items() if v > 0]
            if nz:
                ax2.pie(
                    [v for _, v in nz],
                    labels=[ELEMENT_LABELS[k] for k, _ in nz],
                    autopct="%1.1f%%",
                    colors=[ACCENT, CYAN, OK, WARN, ERR][: len(nz)],
                    textprops={"color": TEXT, "fontsize": 8},
                    wedgeprops={"width": 0.48, "edgecolor": BG},
                )

        # 3. Distribucion Costos Fijos
        ax3 = fig.add_subplot(2, 2, 3)
        style_mpl_ax(ax3, tr(lang, "d_ch_fc"))
        bd = fc_sum["breakdown"]
        if bd:
            ax3.barh([b["tipo"].title() for b in bd], [b["importe_mensual"] for b in bd], color=WARN, height=0.55)
            ax3.invert_yaxis()

        # 4. Utilidad unitaria y Margen Real
        ax4 = fig.add_subplot(2, 2, 4)
        style_mpl_ax(ax4, tr(lang, "d_ch_prof"))
        if prods:
            sorted_p = sorted(prods[:8], key=lambda item: item["utilidad_unitaria"], reverse=True)
            bars = ax4.bar([p["name"][:18] for p in sorted_p], [p["utilidad_unitaria"] for p in sorted_p], color=CYAN, width=0.5)
            ax4.tick_params(axis="x", rotation=15, labelsize=7.5)
            for b, p in zip(bars, sorted_p):
                ax4.text(
                    b.get_x() + b.get_width() / 2,
                    b.get_height(),
                    f"{p['margen_real_venta'] * 100:.1f}%",
                    ha="center",
                    va="bottom",
                    color=TEXT,
                    fontsize=7.5,
                )

        wrap = ttk.Frame(self.tab_dash)
        wrap.pack(fill="both", expand=True, padx=6, pady=4)
        canvas = FigureCanvasTkAgg(fig, master=wrap)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------------------------ Tab 2: Costeo Producto + Foto
    def _build_costeo_tab(self) -> None:
        paned = tk.PanedWindow(self.tab_costeo, orient="horizontal", bg=BG, sashwidth=6, sashrelief="flat")
        paned.pack(fill="both", expand=True, padx=6, pady=6)

        left_card = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10, width=430)
        right_card = tk.Frame(paned, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10)
        paned.add(left_card, minsize=400)
        paned.add(right_card, minsize=560)

        # ---- Left: Photo + Metadata + Cost Summary
        lang = self._lang()
        self.lbl_c_hdr_card = tk.Label(left_card, text=tr(lang, "c_hdr_card"), bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold"))
        self.lbl_c_hdr_card.pack(anchor="w")

        photo_wrap = tk.Frame(left_card, bg=BG, highlightbackground=ACCENT, highlightthickness=1, height=168)
        photo_wrap.pack(fill="x", pady=(6, 4))
        photo_wrap.pack_propagate(False)
        self.lbl_editor_photo = tk.Label(
            photo_wrap,
            text=tr(lang, "c_no_photo"),
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
        )
        self.lbl_editor_photo.pack(fill="both", expand=True)

        pbtns = tk.Frame(left_card, bg=CARD)
        pbtns.pack(fill="x", pady=(0, 8))
        self.btn_c_photo = ttk.Button(pbtns, text=tr(lang, "c_btn_photo"), style="Accent.TButton", command=self._upload_editor_photo)
        self.btn_c_photo.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_c_del_photo = ttk.Button(pbtns, text=tr(lang, "c_btn_del_photo"), style="Ghost.TButton", command=self._clear_editor_photo)
        self.btn_c_del_photo.pack(side="left")

        form = tk.Frame(left_card, bg=CARD)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self.var_p_name = tk.StringVar()
        self.var_p_cat = tk.StringVar(value=PRODUCT_CATEGORIES[0])
        self.var_p_margin = tk.StringVar(value="40")
        self.var_p_qty = tk.StringVar(value="100")

        self.lbl_c_name = tk.Label(form, text=tr(lang, "c_lbl_name"), bg=CARD, fg=TEXT, font=("Segoe UI", 9))
        self.lbl_c_name.grid(row=0, column=0, sticky="w", pady=3, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_name).grid(row=0, column=1, sticky="ew", pady=3)

        self.lbl_c_cat = tk.Label(form, text=tr(lang, "c_lbl_cat"), bg=CARD, fg=TEXT, font=("Segoe UI", 9))
        self.lbl_c_cat.grid(row=1, column=0, sticky="w", pady=3, padx=(0, 8))
        ttk.Combobox(form, textvariable=self.var_p_cat, values=PRODUCT_CATEGORIES, state="readonly").grid(row=1, column=1, sticky="ew", pady=3)

        self.lbl_c_margin = tk.Label(form, text=tr(lang, "c_lbl_margin"), bg=CARD, fg=TEXT, font=("Segoe UI", 9))
        self.lbl_c_margin.grid(row=2, column=0, sticky="w", pady=3, padx=(0, 8))
        m_ent = ttk.Entry(form, textvariable=self.var_p_margin)
        m_ent.grid(row=2, column=1, sticky="ew", pady=3)
        m_ent.bind("<KeyRelease>", lambda _e: self._recalc_editor_summary())

        self.lbl_c_qty = tk.Label(form, text=tr(lang, "c_lbl_qty"), bg=CARD, fg=TEXT, font=("Segoe UI", 9))
        self.lbl_c_qty.grid(row=3, column=0, sticky="w", pady=3, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_qty).grid(row=3, column=1, sticky="ew", pady=3)

        # Price Banner
        banner = tk.Frame(left_card, bg=SECTION_BG, highlightbackground=ACCENT, highlightthickness=1, padx=10, pady=8)
        banner.pack(fill="x", pady=(10, 6))
        self.var_ed_price = tk.StringVar(value="$ 0.00")
        self.var_ed_cpt = tk.StringVar(value="CPT: $ 0.00")
        self.var_ed_profit = tk.StringVar(value="$ 0.00 (0.00%)")

        self.lbl_c_pv = tk.Label(banner, text=tr(lang, "c_lbl_pv"), bg=SECTION_BG, fg=CYAN, font=("Segoe UI", 8, "bold"))
        self.lbl_c_pv.pack(anchor="w")
        tk.Label(banner, textvariable=self.var_ed_price, bg=SECTION_BG, fg=OK, font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(banner, textvariable=self.var_ed_cpt, bg=SECTION_BG, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(banner, textvariable=self.var_ed_profit, bg=SECTION_BG, fg=WARN, font=("Segoe UI", 9)).pack(anchor="w")

        # 5-element breakdown tree
        self.lbl_c_det = tk.Label(left_card, text=tr(lang, "c_lbl_det"), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"))
        self.lbl_c_det.pack(anchor="w", pady=(4, 2))
        self.tree_breakdown = ttk.Treeview(left_card, columns=["elem", "pct", "val"], show="headings", height=5)
        for cid, txt, w, anc in [("elem", "Elemento", 150, "w"), ("pct", "%", 65, "e"), ("val", "Costo ($)", 110, "e")]:
            self.tree_breakdown.heading(cid, text=txt, anchor=anc)
            self.tree_breakdown.column(cid, width=w, anchor=anc)
        self.tree_breakdown.pack(fill="x", pady=(0, 8))

        act_row = tk.Frame(left_card, bg=CARD)
        act_row.pack(fill="x")
        self.btn_c_save = ttk.Button(act_row, text=tr(lang, "c_btn_save"), style="Success.TButton", command=self._save_editor_product)
        self.btn_c_save.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_c_clear = ttk.Button(act_row, text=tr(lang, "c_btn_clear"), style="Ghost.TButton", command=self._clear_editor_form)
        self.btn_c_clear.pack(side="left")

        # ---- Right: Recipe / BOM Builder + Live Pie
        self.lbl_c_hdr_rec = tk.Label(right_card, text=tr(lang, "c_hdr_rec"), bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold"))
        self.lbl_c_hdr_rec.pack(anchor="w")

        add_box = tk.Frame(right_card, bg=PANEL, padx=10, pady=8, highlightbackground=BORDER, highlightthickness=1)
        add_box.pack(fill="x", pady=(6, 8))

        self.var_add_elem = tk.StringVar(value="ING")
        self.var_add_item = tk.StringVar()
        self.var_add_qty = tk.StringVar(value="1")
        self.var_add_dept = tk.StringVar(value="Cocina")
        self.var_add_info = tk.StringVar(value="")

        r1 = tk.Frame(add_box, bg=PANEL)
        r1.pack(fill="x", pady=(0, 6))
        self.lbl_c_elem = tk.Label(r1, text=tr(lang, "c_lbl_elem"), bg=PANEL, fg=TEXT)
        self.lbl_c_elem.pack(side="left", padx=(0, 4))
        self.cb_add_elem = ttk.Combobox(
            r1,
            textvariable=self.var_add_elem,
            values=["ING", "EMQ", "BD", "MOD", "CIF"],
            state="readonly",
            width=7,
        )
        self.cb_add_elem.pack(side="left", padx=(0, 10))
        self.cb_add_elem.bind("<<ComboboxSelected>>", lambda _e: self._refresh_costeo_selectors())

        self.lbl_c_res = tk.Label(r1, text=tr(lang, "c_lbl_res"), bg=PANEL, fg=TEXT)
        self.lbl_c_res.pack(side="left", padx=(0, 4))
        self.cb_add_item = ttk.Combobox(r1, textvariable=self.var_add_item, state="readonly", width=30)
        self.cb_add_item.pack(side="left", padx=(0, 10), fill="x", expand=True)
        self.cb_add_item.bind("<<ComboboxSelected>>", lambda _e: self._update_add_item_preview())

        r2 = tk.Frame(add_box, bg=PANEL)
        r2.pack(fill="x")
        self.lbl_c_rqty = tk.Label(r2, text=tr(lang, "c_lbl_rqty"), bg=PANEL, fg=TEXT)
        self.lbl_c_rqty.pack(side="left", padx=(0, 4))
        ttk.Entry(r2, textvariable=self.var_add_qty, width=10).pack(side="left", padx=(0, 10))

        self.lbl_c_dept = tk.Label(r2, text=tr(lang, "c_lbl_dept"), bg=PANEL, fg=TEXT)
        self.lbl_c_dept.pack(side="left", padx=(0, 4))
        self.cb_add_dept = ttk.Combobox(r2, textvariable=self.var_add_dept, width=18)
        self.cb_add_dept.pack(side="left", padx=(0, 10))

        self.btn_c_add_rec = ttk.Button(r2, text=tr(lang, "c_btn_add_rec"), style="Accent.TButton", command=self._add_recipe_line)
        self.btn_c_add_rec.pack(side="right")

        tk.Label(add_box, textvariable=self.var_add_info, bg=PANEL, fg=CYAN, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(5, 0))

        # Recipe Treeview
        cols_r = ["elem", "item", "qty", "uc", "tot", "unit", "dept"]
        self.tree_recipe = ttk.Treeview(right_card, columns=cols_r, show="headings", height=11)
        specs_r = [
            ("elem", "Tipo", 55, "center"),
            ("item", "Insumo / Concepto", 220, "w"),
            ("qty", "Cantidad", 80, "e"),
            ("uc", "Precio Unit.", 95, "e"),
            ("tot", "Costo Total", 105, "e"),
            ("unit", "Unidad", 85, "w"),
            ("dept", "Departamento", 120, "w"),
        ]
        for cid, txt, w, anc in specs_r:
            self.tree_recipe.heading(cid, text=txt, anchor=anc)
            self.tree_recipe.column(cid, width=w, anchor=anc)
        self.tree_recipe.pack(fill="both", expand=True)

        rec_btns = tk.Frame(right_card, bg=CARD)
        rec_btns.pack(fill="x", pady=(6, 4))
        self.btn_c_edit_qty = ttk.Button(rec_btns, text=tr(lang, "c_btn_edit_qty"), style="Ghost.TButton", command=self._edit_recipe_line_qty)
        self.btn_c_edit_qty.pack(side="left", padx=(0, 4))
        self.btn_c_rm_line = ttk.Button(rec_btns, text=tr(lang, "c_btn_rm_line"), style="Danger.TButton", command=self._remove_recipe_line)
        self.btn_c_rm_line.pack(side="left")

        # Mini Chart inside right panel
        self.recipe_chart_wrap = ttk.Frame(right_card)
        self.recipe_chart_wrap.pack(fill="x", pady=(4, 0))

    def _refresh_costeo_selectors(self) -> None:
        elem = self.var_add_elem.get().upper()
        roles = self.repo.list_labor_roles()
        depts = [r["departamento"] for r in roles] or ["Cocina", "Atencion al cliente"]
        self.cb_add_dept["values"] = depts
        if not self.var_add_dept.get() or self.var_add_dept.get() not in depts:
            self.var_add_dept.set(depts[0])

        self._selector_lookup: dict[str, tuple[float, str]] = {}
        if elem in ("ING", "EMQ", "BD"):
            for s in self.repo.list_supplies(elem):
                self._selector_lookup[s["name"]] = (s["precio_con_error"], s["unidad_medida"])
        elif elem == "MOD":
            for r in roles:
                lbl = f"{r['departamento']} (min)"
                self._selector_lookup[lbl] = (r["valor_minuto_con_factor"], "Minutos")
        else:  # CIF
            fc_sum = self.repo.get_fixed_costs_summary()
            for b in fc_sum["cif_rates"]:
                lbl = f"Tasa CIF / {b['unidad']}"
                self._selector_lookup[lbl] = (b["tasa_cif"], b["unidad"])

        names = list(self._selector_lookup.keys())
        self.cb_add_item["values"] = names
        if names:
            self.var_add_item.set(names[0])
        else:
            self.var_add_item.set("")
        self._update_add_item_preview()

    def _update_add_item_preview(self) -> None:
        key = self.var_add_item.get()
        if hasattr(self, "_selector_lookup") and key in self._selector_lookup:
            uc, ulabel = self._selector_lookup[key]
            self.var_add_info.set(f"Costo unitario vigente: {fmt_money(uc)} por {ulabel}")
        else:
            self.var_add_info.set("No hay elementos cargados en esta categoria.")

    def _refresh_editor_photo(self) -> None:
        p = self.repo.resolve_media_path(self.editing_photo_rel)
        img = load_tk_image(p, (280, 158))
        if img is not None:
            self._editor_photo_tk = img
            self.lbl_editor_photo.configure(image=img, text="")
        else:
            self._editor_photo_tk = None
            self.lbl_editor_photo.configure(image="", text=tr(self._lang(), "c_no_photo"))

    def _upload_editor_photo(self) -> None:
        path = filedialog.askopenfilename(title="Seleccionar foto del producto", filetypes=IMAGE_FILETYPES, parent=self)
        if not path:
            return
        try:
            rel = self.repo.save_product_photo(path)
            self.editing_photo_rel = rel
            if self.editing_product_id is not None:
                self.repo.update_product_photo(self.editing_product_id, rel)
                self._render_catalog_and_budget_tab()
            self._refresh_editor_photo()
            self.status_var.set("Foto del producto cargada.")
        except Exception as exc:
            messagebox.showerror("Error al cargar foto", str(exc), parent=self)

    def _clear_editor_photo(self) -> None:
        self.editing_photo_rel = None
        if self.editing_product_id is not None:
            self.repo.update_product_photo(self.editing_product_id, None)
            self._render_catalog_and_budget_tab()
        self._refresh_editor_photo()

    def _add_recipe_line(self) -> None:
        elem = self.var_add_elem.get().upper()
        item_name = self.var_add_item.get()
        if not item_name or item_name not in getattr(self, "_selector_lookup", {}):
            messagebox.showwarning("Seleccion", "Selecciona un insumo o recurso valido.", parent=self)
            return
        try:
            qty = float(self.var_add_qty.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Cantidad invalida", "Ingresa una cantidad numerica positiva.", parent=self)
            return
        uc, ulabel = self._selector_lookup[item_name]
        self.editing_items.append(
            {
                "element_type": elem,
                "item_name": item_name,
                "quantity": qty,
                "unit_cost": uc,
                "unit_label": ulabel,
                "departamento": self.var_add_dept.get().strip(),
            }
        )
        self._recalc_editor_summary()

    def _edit_recipe_line_qty(self) -> None:
        sel = self.tree_recipe.selection()
        if not sel:
            return
        idx = self.tree_recipe.index(sel[0])
        if idx >= len(self.editing_items):
            return
        cur = self.editing_items[idx]["quantity"]
        val = simpledialog.askfloat("Editar Cantidad", f"Nueva cantidad para {self.editing_items[idx]['item_name']}:", initialvalue=cur, minvalue=0.0001, parent=self)
        if val is not None:
            self.editing_items[idx]["quantity"] = float(val)
            self._recalc_editor_summary()

    def _remove_recipe_line(self) -> None:
        sel = self.tree_recipe.selection()
        if not sel:
            return
        idx = self.tree_recipe.index(sel[0])
        if 0 <= idx < len(self.editing_items):
            self.editing_items.pop(idx)
            self._recalc_editor_summary()

    def _clear_editor_form(self) -> None:
        self.editing_product_id = None
        self.editing_photo_rel = None
        self.editing_items = []
        self.var_p_name.set("")
        self.var_p_cat.set(PRODUCT_CATEGORIES[0])
        self.var_p_margin.set("40")
        self.var_p_qty.set("100")
        self._refresh_editor_photo()
        self._recalc_editor_summary()
        self.status_var.set("Formulario limpio listo para un nuevo producto.")

    def _load_product_into_editor(self, product_id: int) -> None:
        prod = self.repo.get_product(product_id)
        if not prod:
            return
        self.editing_product_id = prod["id"]
        self.editing_photo_rel = prod["photo_rel_path"]
        self.editing_items = [dict(it) for it in prod["items"]]
        self.var_p_name.set(prod["name"])
        self.var_p_cat.set(prod["category"])
        self.var_p_margin.set(f"{prod['margen_objetivo'] * 100:.2f}".rstrip("0").rstrip("."))
        self.var_p_qty.set(f"{prod['planned_monthly_qty']:.0f}")
        self._refresh_editor_photo()
        self._recalc_editor_summary()

    def _recalc_editor_summary(self) -> None:
        try:
            margin = float(self.var_p_margin.get() or 0.0) / 100.0
        except ValueError:
            margin = 0.0
        res = calc_product_costing(self.editing_items, margin, pricing_mode=self.cfg["pricing_mode"])

        self.var_ed_price.set(fmt_money(res["precio_venta"]))
        self.var_ed_cpt.set(f"Costo Total (CPT): {fmt_money(res['cpt'])}")
        self.var_ed_profit.set(
            f"Utilidad: {fmt_money(res['utilidad_unitaria'])}  |  Margen real venta: {fmt_pct(res['margen_real_venta'])}"
        )

        # Breakdown table
        for item_id in self.tree_breakdown.get_children():
            self.tree_breakdown.delete(item_id)
        for code in ELEMENT_CODES:
            val = res["totales"][code]
            sh = res["shares"][code]
            self.tree_breakdown.insert("", "end", values=[ELEMENT_LABELS[code], fmt_pct(sh), fmt_money(val)])

        # Recipe table
        for item_id in self.tree_recipe.get_children():
            self.tree_recipe.delete(item_id)
        for it in self.editing_items:
            tot = float(it["quantity"]) * float(it["unit_cost"])
            self.tree_recipe.insert(
                "",
                "end",
                values=[
                    it["element_type"],
                    it["item_name"],
                    f"{it['quantity']:,.2f}",
                    fmt_money(it["unit_cost"]),
                    fmt_money(tot),
                    it["unit_label"],
                    it.get("departamento", ""),
                ],
            )

        # Mini chart
        for w in self.recipe_chart_wrap.winfo_children():
            w.destroy()
        fig = Figure(figsize=(5.5, 1.9), dpi=90, facecolor=CARD)
        fig.subplots_adjust(left=0.04, right=0.96, top=0.86, bottom=0.12)
        ax = fig.add_subplot(1, 1, 1)
        style_mpl_ax(ax, tr(self._lang(), "c_ch_comp"))
        nz = [(ELEMENT_LABELS[c], res["totales"][c]) for c in ELEMENT_CODES if res["totales"][c] > 0]
        if nz:
            ax.barh([k for k, _ in nz], [v for _, v in nz], color=[ACCENT, CYAN, OK, WARN, ERR][: len(nz)], height=0.55)
            ax.invert_yaxis()
        else:
            ax.text(0.5, 0.5, "Agrega insumos, MOD o CIF a la receta", ha="center", va="center", color=MUTED, transform=ax.transAxes)
        c = FigureCanvasTkAgg(fig, master=self.recipe_chart_wrap)
        c.draw()
        c.get_tk_widget().pack(fill="x")

    def _save_editor_product(self) -> None:
        try:
            margin = float(self.var_p_margin.get() or 0.0) / 100.0
            qty = float(self.var_p_qty.get() or 100.0)
            pid = self.repo.save_product(
                name=self.var_p_name.get(),
                category=self.var_p_cat.get(),
                margen_objetivo=margin,
                items=self.editing_items,
                photo_rel_path=self.editing_photo_rel,
                planned_monthly_qty=qty,
                product_id=self.editing_product_id,
            )
            self.editing_product_id = pid
            self.refresh_all()
            self.status_var.set(f"Producto '{self.var_p_name.get().strip()}' guardado en base de datos.")
        except Exception as exc:
            messagebox.showerror("No se pudo guardar", str(exc), parent=self)

    # ------------------------------------------------------------------ Tab 3: Visual Catalog & Sales Budget
    def _render_catalog_and_budget_tab(self) -> None:
        for w in self.tab_catalog.winfo_children():
            w.destroy()
        self._catalog_photos_tk = []

        prods = self.repo.list_products()
        fc_sum = self.repo.get_fixed_costs_summary()

        lang = self._lang()
        top_bar = ttk.Frame(self.tab_catalog, style="Panel.TFrame", padding=(10, 6))
        top_bar.pack(fill="x")
        ttk.Label(top_bar, text=f"📸 ({len(prods)})", style="PanelText.TLabel").pack(side="left")
        ttk.Button(top_bar, text=tr(lang, "cat_btn_new"), style="Success.TButton", command=lambda: (self._clear_editor_form(), self.nb.select(1))).pack(side="right")

        # Gallery Scrollable Cards
        gal_wrap = ScrollableFrame(self.tab_catalog, bg=BG)
        gal_wrap.pack(fill="both", expand=True, padx=6, pady=(6, 4))
        grid = gal_wrap.inner
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="catcard")

        for idx, p in enumerate(prods):
            r, c = divmod(idx, 4)
            card = tk.Frame(grid, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=8)
            card.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)

            img_box = tk.Frame(card, bg=BG, height=112)
            img_box.pack(fill="x", pady=(0, 6))
            img_box.pack_propagate(False)
            tk_img = load_tk_image(self.repo.resolve_media_path(p["photo_rel_path"]), (220, 108))
            if tk_img is not None:
                self._catalog_photos_tk.append(tk_img)
                tk.Label(img_box, image=tk_img, bg=BG).pack(fill="both", expand=True)
            else:
                tk.Label(img_box, text="📷 Sin foto", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(fill="both", expand=True)

            tk.Label(card, text=p["name"], bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
            tk.Label(card, text=f"{p['category']}  •  Meta: {p['planned_monthly_qty']:.0f} u/mes", bg=CARD, fg=MUTED, font=("Segoe UI", 8), anchor="w").pack(fill="x")
            tk.Label(card, text=f"Venta: {fmt_money(p['precio_venta'], 0)}  |  CPT: {fmt_money(p['cpt'], 0)}", bg=CARD, fg=OK, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x", pady=(3, 0))
            tk.Label(card, text=f"Utilidad: {fmt_money(p['utilidad_unitaria'], 0)} ({fmt_pct(p['margen_real_venta'])})", bg=CARD, fg=CYAN, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(0, 6))

            brow = tk.Frame(card, bg=CARD)
            brow.pack(fill="x")
            pid = p["id"]
            ttk.Button(brow, text=tr(lang, "cat_btn_cost"), style="Accent.TButton", command=lambda x=pid: (self._load_product_into_editor(x), self.nb.select(1))).pack(side="left", padx=(0, 3))
            ttk.Button(brow, text=tr(lang, "cat_btn_photo"), style="Ghost.TButton", command=lambda x=pid: self._quick_upload_photo(x)).pack(side="left", padx=(0, 3))
            ttk.Button(brow, text=tr(lang, "cat_btn_del"), style="Danger.TButton", command=lambda x=pid: self._delete_product(x)).pack(side="right")

        # Bottom: Monthly Sales Budget & Break-Even Panel
        b_box = tk.Frame(self.tab_catalog, bg=CARD, highlightbackground=ACCENT, highlightthickness=1, padx=10, pady=8)
        b_box.pack(fill="x", padx=6, pady=(2, 6))

        budget = calc_sales_budget_and_breakeven(
            [{"name": p["name"], "qty_monthly": p["planned_monthly_qty"], "price": p["precio_venta"], "cpt": p["cpt"]} for p in prods],
            fc_sum["total_mensual"],
        )
        be_rev = fmt_money(budget["breakeven_revenue"], 0) if budget["breakeven_revenue"] else "N/D"
        be_u = f"{budget['breakeven_units']:,.0f} u" if budget["breakeven_units"] else "N/D"
        summary_txt = (
            f"PRESUPUESTO MENSUAL:   Ingresos Proyectados: {fmt_money(budget['total_revenue'], 0)}   |   "
            f"Costos Variables: {fmt_money(budget['total_variable_cost'], 0)}   |   "
            f"Margen Contribucion: {fmt_money(budget['total_contribution'], 0)} ({fmt_pct(budget['contribution_ratio'])})   |   "
            f"Costos Fijos: {fmt_money(fc_sum['total_mensual'], 0)}   |   "
            f"Utilidad Op. Neta: {fmt_money(budget['net_operating_profit'], 0)}   |   "
            f"PUNTO EQUILIBRIO: {be_rev} ({be_u})"
        )
        tk.Label(b_box, text=summary_txt, bg=CARD, fg=OK if budget["net_operating_profit"] >= 0 else ERR, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")

        cols_b = ["id", "prod", "qty", "price", "cpt", "rev", "mc"]
        tree_b = ttk.Treeview(b_box, columns=cols_b, show="headings", height=4)
        for cid, txt, w, anc in [
            ("id", "ID", 45, "center"),
            ("prod", "Producto (doble clic para editar Meta U/mes)", 290, "w"),
            ("qty", "Meta U/mes", 95, "e"),
            ("price", "Precio Venta", 120, "e"),
            ("cpt", "CPT Unitario", 120, "e"),
            ("rev", "Ingreso Mensual", 140, "e"),
            ("mc", "Margen Contrib.", 140, "e"),
        ]:
            tree_b.heading(cid, text=txt, anchor=anc)
            tree_b.column(cid, width=w, anchor=anc)
        for p, ln in zip(prods, budget["lines"]):
            tree_b.insert(
                "",
                "end",
                iid=str(p["id"]),
                values=[
                    p["correlativo"],
                    p["name"],
                    f"{p['planned_monthly_qty']:,.0f}",
                    fmt_money(p["precio_venta"]),
                    fmt_money(p["cpt"]),
                    fmt_money(ln["rev"], 0),
                    fmt_money(ln["mc"], 0),
                ],
            )
        tree_b.pack(fill="x", pady=(6, 0))
        tree_b.bind("<Double-1>", lambda _e: self._edit_planned_qty_from_tree(tree_b))

    def _quick_upload_photo(self, product_id: int) -> None:
        path = filedialog.askopenfilename(title="Seleccionar foto del producto", filetypes=IMAGE_FILETYPES, parent=self)
        if not path:
            return
        try:
            rel = self.repo.save_product_photo(path)
            self.repo.update_product_photo(product_id, rel)
            if self.editing_product_id == product_id:
                self.editing_photo_rel = rel
                self._refresh_editor_photo()
            self.refresh_all()
            self.status_var.set("Foto actualizada en el catalogo.")
        except Exception as exc:
            messagebox.showerror("Error al cargar foto", str(exc), parent=self)

    def _delete_product(self, product_id: int) -> None:
        if not messagebox.askyesno("Eliminar producto", "¿Eliminar este producto costeado?", parent=self):
            return
        self.repo.delete_product(product_id)
        if self.editing_product_id == product_id:
            self._clear_editor_form()
        self.refresh_all()

    def _edit_planned_qty_from_tree(self, tree: ttk.Treeview) -> None:
        sel = tree.selection()
        if not sel:
            return
        pid = int(sel[0])
        prod = self.repo.get_product(pid)
        if not prod:
            return
        val = simpledialog.askfloat(
            "Meta Mensual de Ventas",
            f"Unidades proyectadas al mes para '{prod['name']}':",
            initialvalue=prod["planned_monthly_qty"],
            minvalue=0.0,
            parent=self,
        )
        if val is not None:
            self.repo.update_product_planned_qty(pid, val)
            self.refresh_all()

    # ------------------------------------------------------------------ Tab 4: Supplies (ING / EMQ / BD)
    def _build_supplies_tab(self) -> None:
        lang = self._lang()
        top = ttk.Frame(self.tab_supplies, style="Panel.TFrame", padding=(10, 8))
        top.pack(fill="x")

        self.var_sup_filter = tk.StringVar(value="TODAS")
        self.lbl_sup_hdr = ttk.Label(top, text=tr(lang, "sup_hdr"), style="PanelText.TLabel")
        self.lbl_sup_hdr.pack(side="left", padx=(0, 8))
        self.rb_sup_filters: list[ttk.Radiobutton] = []
        for label, val in zip(tr(lang, "sup_filters"), ["TODAS", "ING", "EMQ", "BD"]):
            rb = ttk.Radiobutton(top, text=label, value=val, variable=self.var_sup_filter, command=self._refresh_supplies_table)
            rb.pack(side="left", padx=4)
            self.rb_sup_filters.append(rb)

        form = tk.Frame(self.tab_supplies, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        form.pack(fill="x", padx=6, pady=6)

        self.var_s_cat = tk.StringVar(value="ING")
        self.var_s_name = tk.StringVar()
        self.var_s_lote = tk.StringVar(value="0")
        self.var_s_unid_lote = tk.StringVar(value="1")
        self.var_s_err = tk.StringVar(value="0")
        self.var_s_med = tk.StringVar(value="Gramos")

        fields = [
            ("Categoria:", ttk.Combobox(form, textvariable=self.var_s_cat, values=["ING", "EMQ", "BD"], state="readonly", width=7)),
            ("Nombre:", ttk.Entry(form, textvariable=self.var_s_name, width=24)),
            ("Precio Lote ($):", ttk.Entry(form, textvariable=self.var_s_lote, width=12)),
            ("Unidades Lote:", ttk.Entry(form, textvariable=self.var_s_unid_lote, width=10)),
            ("Margen Error (%):", ttk.Entry(form, textvariable=self.var_s_err, width=8)),
            ("Unidad Medida:", ttk.Entry(form, textvariable=self.var_s_med, width=12)),
        ]
        for lbl, w in fields:
            tk.Label(form, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(6, 3))
            w.pack(side="left", padx=(0, 6))

        self.btn_sup_save = ttk.Button(form, text=tr(lang, "sup_btn_save"), style="Success.TButton", command=self._save_supply)
        self.btn_sup_save.pack(side="right", padx=3)
        self.btn_sup_clear = ttk.Button(form, text=tr(lang, "sup_btn_clear"), style="Ghost.TButton", command=self._clear_supply_form)
        self.btn_sup_clear.pack(side="right", padx=3)

        cols = ["cat", "corr", "name", "plote", "ulote", "sin_e", "err", "con_e", "med"]
        self.tree_supplies = ttk.Treeview(self.tab_supplies, columns=cols, show="headings", height=18)
        for cid, txt, w, anc in [
            ("cat", "Cat.", 55, "center"),
            ("corr", "#", 45, "center"),
            ("name", "Nombre del Insumo", 260, "w"),
            ("plote", "Precio Lote", 120, "e"),
            ("ulote", "Unidades Lote", 110, "e"),
            ("sin_e", "Unit. sin Error", 125, "e"),
            ("err", "Margen Error", 95, "e"),
            ("con_e", "Unit. con Error", 125, "e"),
            ("med", "Unidad", 100, "w"),
        ]:
            self.tree_supplies.heading(cid, text=txt, anchor=anc)
            self.tree_supplies.column(cid, width=w, anchor=anc)
        self.tree_supplies.pack(fill="both", expand=True, padx=6, pady=(0, 4))
        self.tree_supplies.bind("<Double-1>", lambda _e: self._load_supply_for_edit())

        bot = tk.Frame(self.tab_supplies, bg=BG, padx=6, pady=4)
        bot.pack(fill="x")
        self.btn_sup_edit = ttk.Button(bot, text=tr(lang, "sup_btn_edit"), style="Accent.TButton", command=self._load_supply_for_edit)
        self.btn_sup_edit.pack(side="left", padx=(0, 4))
        self.btn_sup_del = ttk.Button(bot, text=tr(lang, "sup_btn_del"), style="Danger.TButton", command=self._delete_supply)
        self.btn_sup_del.pack(side="left")

    def _refresh_supplies_table(self) -> None:
        cat = self.var_sup_filter.get()
        rows = self.repo.list_supplies(None if cat == "TODAS" else cat)
        for iid in self.tree_supplies.get_children():
            self.tree_supplies.delete(iid)
        for s in rows:
            self.tree_supplies.insert(
                "",
                "end",
                iid=str(s["id"]),
                values=[
                    s["category"],
                    s["correlativo"],
                    s["name"],
                    fmt_money(s["precio_lote"]),
                    f"{s['unidades_lote']:,.2f}",
                    fmt_money(s["precio_sin_error"]),
                    fmt_pct(s["margen_error"]),
                    fmt_money(s["precio_con_error"]),
                    s["unidad_medida"],
                ],
            )

    def _clear_supply_form(self) -> None:
        self.editing_supply_id = None
        self.var_s_name.set("")
        self.var_s_lote.set("0")
        self.var_s_unid_lote.set("1")
        self.var_s_err.set("0")

    def _load_supply_for_edit(self) -> None:
        sel = self.tree_supplies.selection()
        if not sel:
            return
        sid = int(sel[0])
        for s in self.repo.list_supplies():
            if s["id"] == sid:
                self.editing_supply_id = sid
                self.var_s_cat.set(s["category"])
                self.var_s_name.set(s["name"])
                self.var_s_lote.set(str(s["precio_lote"]))
                self.var_s_unid_lote.set(str(s["unidades_lote"]))
                self.var_s_err.set(f"{s['margen_error'] * 100:.2f}")
                self.var_s_med.set(s["unidad_medida"])
                break

    def _save_supply(self) -> None:
        try:
            self.repo.save_supply(
                category=self.var_s_cat.get(),
                name=self.var_s_name.get(),
                precio_lote=float(self.var_s_lote.get() or 0.0),
                unidades_lote=float(self.var_s_unid_lote.get() or 1.0),
                margen_error=float(self.var_s_err.get() or 0.0) / 100.0,
                unidad_medida=self.var_s_med.get(),
                supply_id=self.editing_supply_id,
            )
            self._clear_supply_form()
            self.refresh_all()
            self.status_var.set("Insumo guardado correctamente.")
        except Exception as exc:
            messagebox.showerror("Error guardando insumo", str(exc), parent=self)

    def _delete_supply(self) -> None:
        sel = self.tree_supplies.selection()
        if not sel:
            return
        self.repo.delete_supply(int(sel[0]))
        self._clear_supply_form()
        self.refresh_all()

    # ------------------------------------------------------------------ Tab 5: Labor MOD & Factor Prestacional
    def _build_labor_tab(self) -> None:
        lang = self._lang()
        top_box = tk.Frame(self.tab_labor, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        top_box.pack(fill="x", padx=6, pady=6)

        self.lbl_lab_hdr = tk.Label(top_box, text=tr(lang, "lab_hdr"), bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold"))
        self.lbl_lab_hdr.pack(anchor="w")

        ctrl = tk.Frame(top_box, bg=CARD)
        ctrl.pack(fill="x", pady=(6, 4))
        self.var_factor_lbl = tk.StringVar()
        tk.Label(ctrl, textvariable=self.var_factor_lbl, bg=CARD, fg=OK, font=("Segoe UI", 10, "bold")).pack(side="left")

        tk.Label(ctrl, text="Calculo Dias Habiles:", bg=CARD, fg=TEXT).pack(side="right", padx=(10, 4))
        cb_wd = ttk.Combobox(ctrl, textvariable=self.workdays_mode_var, values=["corregido", "exacto_sheets"], state="readonly", width=15)
        cb_wd.pack(side="right")
        cb_wd.bind("<<ComboboxSelected>>", lambda _e: self._on_workdays_mode_changed())

        # CRUD Form for roles
        rform = tk.Frame(self.tab_labor, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        rform.pack(fill="x", padx=6, pady=(0, 6))

        self.var_r_dept = tk.StringVar()
        self.var_r_sal = tk.StringVar(value="1423500")
        self.var_r_emp = tk.StringVar(value="1")
        self.var_r_aus = tk.StringVar(value="0")
        self.var_r_hr = tk.StringVar(value="8")

        for lbl, var, w in [
            ("Departamento / Cargo:", self.var_r_dept, 22),
            ("Salario Mensual ($):", self.var_r_sal, 12),
            ("Empleados:", self.var_r_emp, 6),
            ("Ausencia (dias/año):", self.var_r_aus, 7),
            ("Horas/Dia:", self.var_r_hr, 6),
        ]:
            tk.Label(rform, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(6, 3))
            ttk.Entry(rform, textvariable=var, width=w).pack(side="left", padx=(0, 6))

        self.btn_lab_save = ttk.Button(rform, text=tr(lang, "lab_btn_save"), style="Success.TButton", command=self._save_role)
        self.btn_lab_save.pack(side="right", padx=3)
        ttk.Button(rform, text="🧹", style="Ghost.TButton", command=self._clear_role_form).pack(side="right", padx=3)

        cols = ["corr", "dept", "sal", "emp", "hrd", "d_hab", "h_net", "fac", "vh_sin", "vh_con", "vmin"]
        self.tree_labor = ttk.Treeview(self.tab_labor, columns=cols, show="headings", height=12)
        for cid, txt, w, anc in [
            ("corr", "#", 40, "center"),
            ("dept", "Departamento / Cargo", 210, "w"),
            ("sal", "Salario", 115, "e"),
            ("emp", "Emps.", 55, "center"),
            ("hrd", "Hrs/Dia", 60, "center"),
            ("d_hab", "Dias Hab./Año", 95, "center"),
            ("h_net", "Hrs Netas/Mes", 100, "e"),
            ("fac", "Factor Prest.", 90, "e"),
            ("vh_sin", "$/Hora Sin Fac.", 115, "e"),
            ("vh_con", "$/Hora Con Fac.", 115, "e"),
            ("vmin", "$/Min Con Fac.", 110, "e"),
        ]:
            self.tree_labor.heading(cid, text=txt, anchor=anc)
            self.tree_labor.column(cid, width=w, anchor=anc)
        self.tree_labor.pack(fill="both", expand=True, padx=6, pady=(0, 4))
        self.tree_labor.bind("<Double-1>", lambda _e: self._load_role_for_edit())

        bot = tk.Frame(self.tab_labor, bg=BG, padx=6, pady=4)
        bot.pack(fill="x")
        self.btn_lab_edit = ttk.Button(bot, text=tr(lang, "lab_btn_edit"), style="Accent.TButton", command=self._load_role_for_edit)
        self.btn_lab_edit.pack(side="left", padx=(0, 4))
        self.btn_lab_del = ttk.Button(bot, text=tr(lang, "lab_btn_del"), style="Danger.TButton", command=self._delete_role)
        self.btn_lab_del.pack(side="left")

    def _on_workdays_mode_changed(self) -> None:
        self.repo.update_config(workdays_mode=self.workdays_mode_var.get())
        self.refresh_all()
        self.status_var.set(f"Modo dias habiles actualizado a: {self.workdays_mode_var.get()}")

    def _refresh_labor_view(self) -> None:
        fac = calc_prestacional_factor(self.cfg["prestacional"])
        self.var_factor_lbl.set(
            f"Prestaciones: {fmt_pct(fac['prestaciones'])}   +   Seg. Social: {fmt_pct(fac['seguridad_social'])}   "
            f"=   Recargo Total: {fmt_pct(fac['recargo_total'])}   →   FACTOR PRESTACIONAL: {fac['factor_prestacional']:.4f}"
        )
        for iid in self.tree_labor.get_children():
            self.tree_labor.delete(iid)
        for r in self.repo.list_labor_roles():
            self.tree_labor.insert(
                "",
                "end",
                iid=str(r["id"]),
                values=[
                    r["correlativo"],
                    r["departamento"],
                    fmt_money(r["salario"], 0),
                    r["empleados"],
                    f"{r['horas_dia']:.1f}",
                    r["dias_habiles_anuales"],
                    f"{r['horas_mensuales_netas']:,.0f}",
                    f"{r['factor_prestacional']:.4f}",
                    fmt_money(r["valor_hora_sin_factor"]),
                    fmt_money(r["valor_hora_con_factor"]),
                    fmt_money(r["valor_minuto_con_factor"]),
                ],
            )

    def _clear_role_form(self) -> None:
        self.editing_role_id = None
        self.var_r_dept.set("")
        self.var_r_sal.set("1423500")
        self.var_r_emp.set("1")
        self.var_r_aus.set("0")
        self.var_r_hr.set("8")

    def _load_role_for_edit(self) -> None:
        sel = self.tree_labor.selection()
        if not sel:
            return
        rid = int(sel[0])
        for r in self.repo.list_labor_roles():
            if r["id"] == rid:
                self.editing_role_id = rid
                self.var_r_dept.set(r["departamento"])
                self.var_r_sal.set(str(r["salario"]))
                self.var_r_emp.set(str(r["empleados"]))
                self.var_r_aus.set(str(r["dias_ausencia"]))
                self.var_r_hr.set(str(r["horas_dia"]))
                break

    def _save_role(self) -> None:
        try:
            self.repo.save_labor_role(
                departamento=self.var_r_dept.get(),
                salario=float(self.var_r_sal.get() or 0.0),
                empleados=int(float(self.var_r_emp.get() or 1)),
                dias_ausencia=float(self.var_r_aus.get() or 0.0),
                horas_dia=float(self.var_r_hr.get() or 8.0),
                role_id=self.editing_role_id,
            )
            self._clear_role_form()
            self.refresh_all()
            self.status_var.set("Cargo de Mano de Obra guardado.")
        except Exception as exc:
            messagebox.showerror("Error guardando cargo", str(exc), parent=self)

    def _delete_role(self) -> None:
        sel = self.tree_labor.selection()
        if not sel:
            return
        self.repo.delete_labor_role(int(sel[0]))
        self._clear_role_form()
        self.refresh_all()

    # ------------------------------------------------------------------ Tab 6: Fixed Costs & CIF Rates
    def _build_fixed_tab(self) -> None:
        lang = self._lang()
        form = tk.Frame(self.tab_fixed, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        form.pack(fill="x", padx=6, pady=6)

        self.var_fc_tipo = tk.StringVar(value=FIXED_COST_TYPES[0])
        self.var_fc_con = tk.StringVar()
        self.var_fc_imp = tk.StringVar(value="0")
        self.var_fc_freq = tk.StringVar(value="mensual")

        for lbl, w in [
            ("Tipo:", ttk.Combobox(form, textvariable=self.var_fc_tipo, values=FIXED_COST_TYPES, width=26)),
            ("Concepto:", ttk.Entry(form, textvariable=self.var_fc_con, width=24)),
            ("Importe ($):", ttk.Entry(form, textvariable=self.var_fc_imp, width=14)),
            ("Frecuencia:", ttk.Combobox(form, textvariable=self.var_fc_freq, values=list(FREQUENCIES.keys()), state="readonly", width=13)),
        ]:
            tk.Label(form, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(6, 3))
            w.pack(side="left", padx=(0, 6))

        self.btn_fc_save = ttk.Button(form, text=tr(lang, "fc_btn_save"), style="Success.TButton", command=self._save_fixed_cost)
        self.btn_fc_save.pack(side="right", padx=3)
        ttk.Button(form, text="🧹", style="Ghost.TButton", command=self._clear_fc_form).pack(side="right", padx=3)

        body = ttk.Frame(self.tab_fixed)
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.tree_fixed = ttk.Treeview(left, columns=["corr", "tipo", "con", "imp", "freq", "prom"], show="headings", height=16)
        for cid, txt, w, anc in [
            ("corr", "#", 40, "center"),
            ("tipo", "Tipo", 190, "w"),
            ("con", "Concepto", 190, "w"),
            ("imp", "Importe", 115, "e"),
            ("freq", "Frecuencia", 95, "center"),
            ("prom", "Promedio Mensual", 130, "e"),
        ]:
            self.tree_fixed.heading(cid, text=txt, anchor=anc)
            self.tree_fixed.column(cid, width=w, anchor=anc)
        self.tree_fixed.pack(fill="both", expand=True)
        self.tree_fixed.bind("<Double-1>", lambda _e: self._load_fc_for_edit())

        bot = tk.Frame(left, bg=BG, pady=4)
        bot.pack(fill="x")
        self.btn_fc_edit = ttk.Button(bot, text=tr(lang, "fc_btn_edit"), style="Accent.TButton", command=self._load_fc_for_edit)
        self.btn_fc_edit.pack(side="left", padx=(0, 4))
        self.btn_fc_del = ttk.Button(bot, text=tr(lang, "fc_btn_del"), style="Danger.TButton", command=self._delete_fixed_cost)
        self.btn_fc_del.pack(side="left")

        right = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        right.grid(row=0, column=1, sticky="nsew")

        self.var_fc_total = tk.StringVar(value="COSTO FIJO TOTAL: $ 0.00 / mes")
        tk.Label(right, textvariable=self.var_fc_total, bg=CARD, fg=WARN, font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", pady=(0, 6))

        self.lbl_fc_dist_hdr = tk.Label(right, text=tr(lang, "fc_dist_hdr"), bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold"), anchor="w")
        self.lbl_fc_dist_hdr.pack(fill="x")
        self.tree_fc_bd = ttk.Treeview(right, columns=["tipo", "imp", "pct"], show="headings", height=7)
        for cid, txt, w, anc in [("tipo", "Categoria", 190, "w"), ("imp", "Mensual ($)", 115, "e"), ("pct", "%", 70, "e")]:
            self.tree_fc_bd.heading(cid, text=txt, anchor=anc)
            self.tree_fc_bd.column(cid, width=w, anchor=anc)
        self.tree_fc_bd.pack(fill="x", pady=(4, 10))

        self.lbl_fc_cif_hdr = tk.Label(right, text=tr(lang, "fc_cif_hdr"), bg=CARD, fg=CYAN, font=("Segoe UI", 9, "bold"), anchor="w")
        self.lbl_fc_cif_hdr.pack(fill="x")
        self.tree_cif = ttk.Treeview(right, columns=["unid", "vol", "tasa"], show="headings", height=5)
        for cid, txt, w, anc in [("unid", "Unidad de Medida", 160, "w"), ("vol", "Volumen Mes", 105, "e"), ("tasa", "Tasa CIF ($)", 110, "e")]:
            self.tree_cif.heading(cid, text=txt, anchor=anc)
            self.tree_cif.column(cid, width=w, anchor=anc)
        self.tree_cif.pack(fill="x", pady=(4, 0))
        self.tree_cif.bind("<Double-1>", lambda _e: self._edit_cif_base_vol())

    def _refresh_fixed_view(self) -> None:
        fc_sum = self.repo.get_fixed_costs_summary()
        self.var_fc_total.set(f"COSTO FIJO MENSUAL TOTAL: {fmt_money(fc_sum['total_mensual'])}")

        for trv in (self.tree_fixed, self.tree_fc_bd, self.tree_cif):
            for iid in trv.get_children():
                trv.delete(iid)

        for fc in fc_sum["items"]:
            self.tree_fixed.insert(
                "",
                "end",
                iid=str(fc["id"]),
                values=[fc["correlativo"], fc["tipo"], fc["concepto"], fmt_money(fc["importe"]), fc["frecuencia"], fmt_money(fc["promedio_mensual"])],
            )
        for b in fc_sum["breakdown"]:
            self.tree_fc_bd.insert("", "end", values=[b["tipo"], fmt_money(b["importe_mensual"]), fmt_pct(b["distribucion"])])
        for idx, c in enumerate(fc_sum["cif_rates"]):
            self.tree_cif.insert("", "end", iid=str(idx), values=[c["unidad"], f"{c['volumen_mensual']:,.0f}", fmt_money(c["tasa_cif"])])

    def _clear_fc_form(self) -> None:
        self.editing_fc_id = None
        self.var_fc_con.set("")
        self.var_fc_imp.set("0")
        self.var_fc_freq.set("mensual")

    def _load_fc_for_edit(self) -> None:
        sel = self.tree_fixed.selection()
        if not sel:
            return
        fid = int(sel[0])
        for fc in self.repo.list_fixed_costs():
            if fc["id"] == fid:
                self.editing_fc_id = fid
                self.var_fc_tipo.set(fc["tipo"])
                self.var_fc_con.set(fc["concepto"])
                self.var_fc_imp.set(str(fc["importe"]))
                self.var_fc_freq.set(fc["frecuencia"])
                break

    def _save_fixed_cost(self) -> None:
        try:
            self.repo.save_fixed_cost(
                tipo=self.var_fc_tipo.get(),
                concepto=self.var_fc_con.get(),
                importe=float(self.var_fc_imp.get() or 0.0),
                frecuencia=self.var_fc_freq.get(),
                fc_id=self.editing_fc_id,
            )
            self._clear_fc_form()
            self.refresh_all()
            self.status_var.set("Costo fijo guardado.")
        except Exception as exc:
            messagebox.showerror("Error guardando costo fijo", str(exc), parent=self)

    def _delete_fixed_cost(self) -> None:
        sel = self.tree_fixed.selection()
        if not sel:
            return
        self.repo.delete_fixed_cost(int(sel[0]))
        self._clear_fc_form()
        self.refresh_all()

    def _edit_cif_base_vol(self) -> None:
        sel = self.tree_cif.selection()
        if not sel:
            return
        idx = int(sel[0])
        bases = self.cfg["cif_bases"]
        if 0 <= idx < len(bases):
            cur = bases[idx]["volumen_mensual"]
            val = simpledialog.askfloat(
                "Volumen Mensual Base CIF",
                f"Nuevo volumen mensual para '{bases[idx]['unidad']}':",
                initialvalue=cur,
                minvalue=1.0,
                parent=self,
            )
            if val is not None:
                bases[idx]["volumen_mensual"] = float(val)
                self.repo.update_config(cif_bases=bases)
                self.refresh_all()


def main() -> None:
    app = CostosApp()
    app.mainloop()


if __name__ == "__main__":
    main()
