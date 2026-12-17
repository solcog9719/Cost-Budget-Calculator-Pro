# Calculadora de Custos e Orçamentos Pro — Contabilidade, Kardex & CVU

🌐 **Idioma:** [English](README.md) | [Español](README.es.md) | **Português** | [Français](README.fr.md) | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)


> **Atualização Suite ERP:** Este repositório agora integra uma **Suíte Modular de Contabilidade de Custos com 5 módulos** executada via `python main.py`: (1) Calculadora Padrão/BOM & CVU (`desktop_app.py`), (2) Rateio por Departamentos (`modules/app_departamentos.py`), (3) Custos por Processos AVG/PEPS (`modules/app_procesos.py`), (4) Ordens de Produção OT & Caso Integral (`modules/app_ordenes_integral.py`), e (5) Custos Padrão, Variações & Contabilização PUC (`modules/app_estandar_puc.py`).
**Aplicação nativa de desktop em Python (`Tkinter + Pillow + Matplotlib`)** com banco de dados **SQLite** e **seletor ao vivo em 8 idiomas (`engine/i18n.py`)**, migrando e expandindo sistemas de custeio em Excel (`BARRILAZO.xlsm` / `BARRIL_V2`) para uma suíte completa de **Custeio de Produtos (com Fotos e Logotipo)**, **Livro de Compras & Kardex Custo Médio Ponderado (CPP)**, **Cenários de Custos e Quantidades**, **Ponto de Equilíbrio CVU**, **Contabilidade POS** e **3 Demonstrações Financeiras + Dashboard KPI**.

---

## Principais Recursos

- **Identidade do Negócio & Fotos dos Produtos (`desktop_app.py` + Pillow):**
  - Carregue e salve um **Logotipo do Negócio** no cabeçalho superior e altere o nome comercial a qualquer momento.
  - Envie, visualize e gerencie **fotos para cada produto custeado** (armazenadas em `data/media/`, exibidas no catálogo visual e incorporadas na exportação Excel).
- **Motor de Custeio Unitário (`engine/costing.py`):**
  - Estrutura em 5 elementos: **Ingredientes (`ING`)**, **Embalagens (`EMQ`)**, **Bebidas (`BD`)**, **Mão de Obra Direta (`MOD`)** com fator trabalhista (`1.4738`) e **Custos Indiretos (`CIF`)**.
  - Conversão de lote para custo unitário com margem de perda (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Precificação configurável: **Margem Real sobre Venda** (`CPT / (1 - m)`) ou **Markup sobre Custo** (`CPT * (1 + m)`).
  - Rateio de custos fixos em 8 frequências + calendário de dias úteis (`corregido`: `243` vs `exacto_sheets`: `122`).
- **Livro de Compras & Kardex Custo Médio Ponderado (`ui_kardex_compras.py` + `engine/kardex.py`):**
  - Registro de compras com frete, fornecedores, documentos e forma de pagamento (`efectivo`, `banco`, `credito`).
  - Razão cronológico **CPP**, baixa automática de estoque pelas vendas no POS, alertas de falta, gráficos por fornecedor e sincronização de custos ao catálogo.
- **Cenários & Modelo Custo–Volume–Lucro (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`):**
  - Simulador de variações globais ou por insumo em **preços (%)** e **quantidades (%)**.
  - **Ponto de Equilíbrio** Uniproduto e Multiproduto Ponderado (`Mensual`, `Quincenal`, `Semanal`), Margem de Segurança, `GAO` e curva CVU.
- **Contabilidade POS (`SistemaContableTab` + `engine/accounting.py`):**
  - Vendas POS com baixa automática no Kardex, pagamento de custos fixos, saldos iniciais e **Livro Diário por Partida Dobrada (`Debe == Haber`)**.
- **3 Demonstrações Financeiras + Dashboard KPI (`EstadosFinancierosTab`):**
  - **DRE (Demonstração do Resultado)**, **Fluxo de Caixa** e **Balanço Patrimonial** equilibrado automaticamente (`SUMAS IGUALES = $0.00`), além de **exportação Excel em 9 abas (`engine/storage.py`)**.

---

## Arquitetura

```mermaid
flowchart LR
    SEED["Base Inicial BARRILAZO<br/>data/seed_barrilazo.json"] --> DB["SQLite + Mídia Local<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Motor de Custeio e MOD<br/>engine/costing.py"]
    DB --> KAR["Kardex Médio Ponderado<br/>engine/kardex.py"]
    DB --> SCV["Cenários e CVL<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Contabilidade e 3 Demonstrações<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Interface Desktop Tkinter + Matplotlib<br/>desktop_app.py (10 Abas)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Módulos da Interface (10 Abas)

| # | Aba | Destaques |
|---|---|---|
| 1 | **Dashboard** | KPIs executivos + 4 gráficos Matplotlib (Preço vs CPT, Composição, Custos Fixos, Lucro Unitário) |
| 2 | **Custeio (+ Foto)** | Upload de foto do produto, montagem de receita (`ING/EMQ/BD/MOD/CIF`) e cálculo de preço |
| 3 | **Catálogo** | Galeria visual com miniaturas + Orçamento Mensal de Vendas e Ponto de Equilíbrio |
| 4 | **Insumos** | Cadastro CRUD de Ingredientes, Embalagens e Bebidas com margem de erro |
| 5 | **Mão de Obra** | Encargos trabalhistas (`1.4738`), dias úteis e taxa por hora/minuto |
| 6 | **Custos Fixos** | Custos fixos rateados por frequência + taxas CIF editáveis |
| 7 | **Compras & Kardex** | Livro de compras com frete, Kardex CMP e análise de fornecedores |
| 8 | **Cenários & CVL** | Simulador de preços/quantidades + CVL uniproduto/multiproduto e gráfico |
| 9 | **Contabilidade (PDV)** | Vendas PDV, pagamentos de custos fixos, livro diário e saldos iniciais |
| 10 | **3 Demonstr. & KPIs** | DRE, Fluxo de Caixa, Balanço Patrimonial, 6 KPIs e 4 gráficos executivos |

---

## Instalação e Execução Rápida

```powershell
git clone <URL_DO_REPOSITORIO>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

.\.venv\Scripts\python.exe desktop_app.py
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Documentação Técnica & Licença

- [Arquitetura, Custeio, Mão de Obra e Fotos (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [Kardex Médio Ponderado e CVL (ES)](docs/KARDEX_Y_CVU.md) · [Contabilidade e Demonstrações Financeiras (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [Guia de Operação do Usuário (ES)](docs/GUIA_USUARIO.md)
- Distribuído sob a licença [MIT](LICENSE).
