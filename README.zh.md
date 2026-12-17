# 成本与预算计算器 Pro — 会计核算、加权移动平均库存 (Kardex) 与本量利分析 (CVU)

🌐 **语言:** [English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | **简体中文**


> **ERP 套件升级：** 本仓库现已扩展为通过 `python main.py` 启动的 **5 模块集成成本会计 ERP 套件**：(1) 配方成本、Kardex 与本量利 CVU (`desktop_app.py`)、(2) 部门成本分摊 (`modules/app_departamentos.py`)、(3) 分步法成本核算·加权平均/FIFO (`modules/app_procesos.py`)、(4) 生产工单 OT 与综合成本 (`modules/app_ordenes_integral.py`)、(5) 标准成本、差异分析与 PUC 会计分录 (`modules/app_estandar_puc.py`)。
**原生 Python 桌面应用（`Tkinter + Pillow + Matplotlib`）**，基于 **SQLite** 数据库并内置 **8 种语言实时切换器（`engine/i18n.py`）**。将 Excel 成本核算系统（`BARRILAZO.xlsm` / `BARRIL_V2`）完整迁移并升级为集 **产品成本与配方管理（支持产品图片与企业 Logo）**、**采购账簿与加权平均库存台账 (Kardex CPP)**、**价格与用量敏感性情景模拟**、**本量利保本分析 (CVU)**、**POS 会计记账系统** 与 **三大财务报表及 KPI 仪表盘** 于一体的专业桌面套件。

---

## 核心功能

- **企业品牌标识与产品图片管理 (`desktop_app.py` + Pillow)：**
  - 支持在顶部栏上传并持久化保存自定义**企业 Logo**，随时修改企业名称。
  - 支持为每个核算产品上传、预览和删除**产品照片**（保存在 `data/media/`，并自动嵌入产品目录卡片与 Excel 报表）。
- **单位成本核算引擎 (`engine/costing.py`)：**
  - 五要素配方拆分：**原料 (`ING`)**、**包材 (`EMQ`)**、**饮品 (`BD`)**、含社保福利系数（`1.4738`）的**直接人工 (`MOD`)**，以及**制造费用 (`CIF`)** 分摊率。
  - 批量采购转单位成本并计入损耗/误差率（`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`）。
  - 支持两种定价模式实时切换：**基于售价的真实毛利率**（`CPT / (1 - m)`）或**基于成本的加成率 Markup**（`CPT * (1 + m)`）。
  - 支持 8 种周期频率的固定成本月均分摊，以及工作日历切换（`corregido`: 年均 243 天 vs `exacto_sheets`: 122 天）。
- **采购账簿与加权平均库存台账 (`ui_kardex_compras.py` + `engine/kardex.py`)：**
  - 记录包含运费（`compras + fletes`）、供应商、单据号及付款方式（现金/银行/赊账）的采购业务。
  - 按时间顺序计算 **加权平均单价 (CPP)**，POS 销售按配方自动扣减库存、低库存预警、供应商占比分析及一键同步产品目录成本。
- **情景模拟与本量利模型 (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`)：**
  - 全局或按单品设置 **采购价格 (%)** 与 **配方用量 (%)** 波动，实时测算 `CPT` 变化、当前毛利率及建议调整售价。
  - 完整 **本量利 (CVU)** 模型：单品与加权多品保本点（`月度` / `半月` / `周度`）、财务验算（`利润 = $0`）、安全边际、经营杠杆 (`GAO`)、目标利润测算及 CVU 保本曲线图。
- **POS 会计记账系统 (`SistemaContableTab` + `engine/accounting.py`)：**
  - 支持现金/Nequi/转账/刷卡/赊销等 POS 收款并自动触发 Kardex 成本结转，管理固定费用支付、期初余额及**复式记账凭证账簿（`借方 == 贷方`）**。
- **三大财务报表与高管 KPI 仪表盘 (`EstadosFinancierosTab`)：**
  - **利润表 (P&L)**、**现金流量表**、自动试算平衡的 **资产负债表（`借贷平衡差额 = $0.00`）**，以及含产品缩略图与企业 Logo 的 **9 工作表 Excel 导出（`engine/storage.py`）**。

---

## 系统架构

```mermaid
flowchart LR
    SEED["BARRILAZO 真实初始数据<br/>data/seed_barrilazo.json"] --> DB["SQLite + 媒体图片存储<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["产品成本与人工引擎<br/>engine/costing.py"]
    DB --> KAR["加权平均库存 Kardex<br/>engine/kardex.py"]
    DB --> SCV["情景模拟与量本利 CVP<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["POS 会计与三大报表<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Tkinter + Matplotlib 桌面界面<br/>desktop_app.py (10个标签页)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## 桌面端 10 大功能模块

| # | 标签页 | 核心内容 |
|---|---|---|
| 1 | **高管看板** | 核心 KPI 卡片 + 4 张 Matplotlib 图表（售价 vs CPT、成本构成、固定成本、单位利润） |
| 2 | **产品成本 (+照片)** | 产品照片上传、五要素配方编辑器（`ING/EMQ/BD/MOD/CIF`）、毛利/加成定价 |
| 3 | **产品图库** | 带缩略图的产品视觉卡片库 + 月度销售预算与保本点 |
| 4 | **原料耗材** | 原料、包材、饮品目录的增删改查与损耗计算 |
| 5 | **直接人工** | 社保福利系数（`1.4738`）、工作日计算与工时/分钟费率 |
| 6 | **固定成本** | 按频率折算月均固定成本 + 类别占比与可编辑 CIF 费率 |
| 7 | **采购与加权库存** | 含运费采购账簿、加权平均库存台账与供应商分析图表 |
| 8 | **情景与量本利CVP** | 成本与用量敏感性模拟 + 单品/多品 CVP 与保本曲线图 |
| 9 | **会计记账 (POS)** | POS 销售出库、固定费用支付、复式记账凭证与期初余额 |
| 10 | **三大报表与KPI** | 利润表、现金流量表、资产负债表、6 项 KPI 卡片与 4 张管理图表 |

---

## 快速安装与测试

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

## 技术文档与开源协议

- [架构设计、成本核算、人工与产品图片说明 (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [加权平均库存、情景与本量利 CVP (ES)](docs/KARDEX_Y_CVU.md) · [会计核算与三大财务报表规范 (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [用户操作指南 (ES)](docs/GUIA_USUARIO.md)
- 基于 [MIT License](LICENSE) 开源。
