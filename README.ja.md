# 原価計算・予算管理 Pro — 会計・移動平均在庫 (Kardex)・CVP分析

🌐 **言語:** [English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | **日本語** | [简体中文](README.zh.md)


> **ERPスイート更新:** 本リポジトリは `python main.py` から起動できる**5モジュール統合・原価計算ERPスイート**へ拡張されました：(1) レシピ原価・Kardex・CVU (`desktop_app.py`)、(2) 部門別配賦計算 (`modules/app_departamentos.py`)、(3) 工程別原価計算・平均法/FIFO (`modules/app_procesos.py`)、(4) 製造指図書OT・総合原価 (`modules/app_ordenes_integral.py`)、(5) 標準原価・差異分析・PUC仕訳 (`modules/app_estandar_puc.py`)。
**Python ネイティブデスクトップアプリ (`Tkinter + Pillow + Matplotlib`)** + **SQLite** + **8言語ライブ切替 (`engine/i18n.py`)**。Excelベースの原価計算システム（`BARRILAZO.xlsm` / `BARRIL_V2`）を刷新し、**製品原価計算（写真＆企業ロゴ対応）**、**仕入帳＆総平均法 Kardex (CPP)**、**原価・数量シナリオ分析**、**損益分岐点 (CVU/CVP)**、**POS会計**、**財務三表＋KPIダッシュボード**を統合しました。

---

## 主な機能

- **企業ブランディング＆製品写真管理 (`desktop_app.py` + Pillow):**
  - 上部ヘッダーにカスタム **企業ロゴ** をアップロード・保存し、店舗名をいつでも変更可能。
  - 各製品に **製品写真** を登録可能（`data/media/` に保存され、ビジュアルカタログおよび Excel 出力に自動埋め込み）。
- **単価原価計算エンジン (`engine/costing.py`):**
  - 5要素レシピ構成：**原材料 (`ING`)**、**包材 (`EMQ`)**、**飲料 (`BD`)**、社会保険係数 (`1.4738`) 付き **直接労務費 (`MOD`)**、および **間接製造費 (`CIF`)**。
  - ロット単価から歩留まり・ロス率を加味した単位原価算出 (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`)。
  - 価格設定モード切替：**売価基準粗利率** (`CPT / (1 - m)`) vs **原価マークアップ率** (`CPT * (1 + m)`)。
  - 8種類の支払頻度による固定費月割換算と稼働日数モード切替（`corregido`: 年間243日 vs `exacto_sheets`: 122日）。
- **仕入帳＆加重平均 Kardex (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - 運賃込み仕入記録、仕入先、伝票番号、決済方法（現金・銀行・掛）の管理。
  - 時系列 **総平均単価 (CPP)** 台帳、POS売上によるレシピ自動在庫引落、在庫不足アラート、仕入先構成グラフ、カタログ原価ワンクリック同期。
- **シナリオ＆CVU損益分岐点モデル (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - 全体または原材料別の**単価変動 (%)**・**配合数量変動 (%)** シミュレータ。
  - 単一商品・加重平均複数商品の**損益分岐点**（月次・半月・週次）、安全余裕率、営業レバレッジ (`GAO`)、目標利益逆算、CVUグラフ。
- **POS会計システム (`SistemaContableTab` + `engine/accounting.py`):**
  - POS売上登録（現金・Nequi・振込・カード・売掛）と連動したKardex自動引落、固定費支払登録、期首残高設定、**複式簿記仕訳帳 (`借方 == 貸方`)**。
- **財務三表＆KPIダッシュボード (`EstadosFinancierosTab`):**
  - **損益計算書 (P&L)**、**キャッシュフロー計算書**、自動貸借一致 **貸借対照表 (`差額 = $0.00`)**、および **9シート構成 Excel エクスポート (`engine/storage.py`)**。

---

## アーキテクチャ

```mermaid
flowchart LR
    SEED["BARRILAZO 初期データ<br/>data/seed_barrilazo.json"] --> DB["SQLite + メディア保存<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["原価・労務費エンジン<br/>engine/costing.py"]
    DB --> KAR["総平均法 Kardex<br/>engine/kardex.py"]
    DB --> SCV["シナリオ＆CVP分析<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["会計＆財務三表<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Tkinter + Matplotlib デスクトップUI<br/>desktop_app.py (10タブ)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## デスクトップ UI（全10タブ）

| # | タブ | 主な内容 |
|---|---|---|
| 1 | **ダッシュボード** | KPIカード + 4種のMatplotlibチャート（売価vs原価、原価構成比、固定費、単位利益） |
| 2 | **製品原価 (+写真)** | 製品写真登録、5要素レシピ編集（`ING/EMQ/BD/MOD/CIF`）、売価シミュレーション |
| 3 | **カタログ** | 写真付き製品カード一覧 + 月間売上予算・損益分岐点 |
| 4 | **原材料** | 原材料・包材・飲料の登録とロス率計算 |
| 5 | **直接労務費** | 労務付加係数 (`1.4738`)、稼働日数、時間・分単価算出 |
| 6 | **固定費** | 頻度別固定費の月次換算 + カテゴリ内訳＆CIF配賦率編集 |
| 7 | **仕入・移動平均在庫** | 運賃込仕入帳、総平均Kardex台帳、仕入先別グラフ |
| 8 | **シナリオ・CVP** | 原価/数量感度分析 + 単一/複合CVP・損益分岐図 |
| 9 | **会計 (POS)** | POS売上、固定費支払、複式仕訳帳、期首残高 |
| 10 | **財務3表・KPI** | 損益計算書・CF・貸借対照表・6つのKPIカード・4つの経営グラフ |

---

## クイックスタート & テスト

```powershell
git clone <REPOSITORY_URL>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

.\.venv\Scripts\python.exe desktop_app.py
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 詳細ドキュメント & ライセンス

- [設計・原価計算・労務費・写真仕様 (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [移動平均在庫・シナリオ・CVP分析 (ES)](docs/KARDEX_Y_CVU.md) · [会計システム＆財務三表仕様 (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [ユーザー操作ガイド (ES)](docs/GUIA_USUARIO.md)
- [MIT License](LICENSE) の下で公開されています。
