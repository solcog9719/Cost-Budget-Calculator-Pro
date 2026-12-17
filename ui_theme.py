# -*- coding: utf-8 -*-
"""Tema visual corporativo y utilidades compartidas para Mini-ERP de Costos Pro."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.figure import Figure

BG = "#0F172A"
PANEL = "#111827"
CARD = "#1F2937"
CARD_HI = "#273449"
ROW_ALT = "#162033"
TEXT = "#E5E7EB"
MUTED = "#9CA3AF"
ACCENT = "#2563EB"
ACCENT_HI = "#1D4ED8"
OK = "#10B981"
WARN = "#F59E0B"
ERR = "#EF4444"
CYAN = "#38BDF8"
PURPLE = "#8B5CF6"
BORDER = "#334155"
SECTION_BG = "#1E3A5F"

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Yu Gothic", "Segoe UI", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False


def fmt_money(value: float, symbol: str = "$", decimals: int = 2) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = 0.0
    if v < 0:
        return f"-{symbol} {abs(v):,.{decimals}f}"
    return f"{symbol} {v:,.{decimals}f}"


def fmt_num(value: float, decimals: int = 2) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = 0.0
    if decimals == 0:
        return f"{v:,.0f}"
    return f"{v:,.{decimals}f}"


def fmt_pct(value: float, decimals: int = 2) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = 0.0
    return f"{v * 100:,.{decimals}f}%"


def parse_float(text: str | float | int | None, default: float = 0.0) -> float:
    if text is None:
        return default
    if isinstance(text, (int, float)):
        return float(text)
    s = str(text).strip().replace("$", "").replace("S/.", "").replace("COP", "").replace("PEN", "").strip()
    if not s:
        return default
    # Normaliza separadores comunes (1,234.56 o 1.234,56)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return default


def apply_dark_ttk_style(root: tk.Misc) -> ttk.Style:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(".", background=BG, foreground=TEXT, fieldbackground=CARD, font=("Segoe UI", 10))
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED)
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    style.configure(
        "TNotebook",
        background=BG,
        borderwidth=0,
        tabmargins=[2, 4, 2, 0],
    )
    style.configure(
        "TNotebook.Tab",
        background=CARD,
        foreground=MUTED,
        padding=(14, 8),
        font=("Segoe UI", 10, "bold"),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", ACCENT), ("active", CARD_HI)],
        foreground=[("selected", "#FFFFFF"), ("active", TEXT)],
    )
    style.configure(
        "Treeview",
        background=CARD,
        foreground=TEXT,
        fieldbackground=CARD,
        bordercolor=BORDER,
        rowheight=26,
        font=("Segoe UI", 9),
    )
    style.configure(
        "Treeview.Heading",
        background=PANEL,
        foreground=CYAN,
        relief="flat",
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#FFFFFF")])
    style.configure("TEntry", fieldbackground=PANEL, foreground=TEXT, bordercolor=BORDER, insertcolor=TEXT)
    style.configure("TCombobox", fieldbackground=PANEL, background=CARD, foreground=TEXT, arrowcolor=CYAN)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", PANEL)],
        foreground=[("readonly", TEXT)],
        selectbackground=[("readonly", ACCENT)],
    )
    style.configure(
        "Accent.TButton",
        background=ACCENT,
        foreground="#FFFFFF",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 7),
        borderwidth=0,
    )
    style.map("Accent.TButton", background=[("active", ACCENT_HI)])
    style.configure(
        "Success.TButton",
        background=OK,
        foreground="#06281E",
        font=("Segoe UI", 10, "bold"),
        padding=(12, 7),
        borderwidth=0,
    )
    style.configure(
        "Secondary.TButton",
        background=CARD_HI,
        foreground=TEXT,
        font=("Segoe UI", 9, "bold"),
        padding=(10, 6),
        borderwidth=0,
    )
    style.configure("TSeparator", background=BORDER)
    return style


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


def make_figure(figsize: tuple[float, float] = (6.4, 3.8), dpi: int = 100) -> Figure:
    fig = Figure(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(BG)
    return fig


def make_kpi_card(
    parent: tk.Misc,
    title: str,
    value_var: tk.StringVar,
    sub_var: tk.StringVar | None = None,
    accent: str = ACCENT,
) -> tk.Frame:
    card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    bar = tk.Frame(card, bg=accent, height=3)
    bar.pack(fill="x", side="top")
    inner = tk.Frame(card, bg=CARD, padx=12, pady=8)
    inner.pack(fill="both", expand=True)
    tk.Label(inner, text=title.upper(), bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
    tk.Label(inner, textvariable=value_var, bg=CARD, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(
        anchor="w", pady=(2, 0)
    )
    if sub_var is not None:
        tk.Label(inner, textvariable=sub_var, bg=CARD, fg=CYAN, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))
    return card
