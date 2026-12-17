# Calculateur de Coûts et Budgets Pro — Comptabilité, Kardex & CVU

🌐 **Langue :** [English](README.md) | [Español](README.es.md) | [Português](README.pt.md) | **Français** | [Deutsch](README.de.md) | [Italiano](README.it.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)


> **Mise à jour Suite ERP :** Ce dépôt intègre désormais une **Suite Modulaire de Comptabilité Analytique en 5 modules** lancée via `python main.py` : (1) Coût Standard/Recettes & CVU (`desktop_app.py`), (2) Répartition par Départements (`modules/app_departamentos.py`), (3) Coût par Processus CMP/FIFO (`modules/app_procesos.py`), (4) Ordres de Fabrication OT & Cas Intégral (`modules/app_ordenes_integral.py`), et (5) Coûts Standards, Écarts & Comptabilité PUC (`modules/app_estandar_puc.py`).
**Application desktop Python native (`Tkinter + Pillow + Matplotlib`)** adossée à **SQLite** avec **sélecteur en direct de 8 langues (`engine/i18n.py`)**, migrant et enrichissant des systèmes Excel (`BARRILAZO.xlsm` / `BARRIL_V2`) vers une suite complète : **Calcul de Coût Produit (avec Photos & Logo)**, **Livre d'Achats & Kardex Coût Moyen Pondéré (CMP)**, **Scénarios Coûts/Quantités**, **Seuil de Rentabilité CVU**, **Comptabilité POS** et **3 États Financiers + Tableau de Bord KPI**.

---

## Fonctionnalités Clés

- **Identité d'Entreprise & Photos Produits (`desktop_app.py` + Pillow) :**
  - Importez et enregistrez un **Logo d'Entreprise** dans l'en-tête supérieur et modifiez le nom commercial à tout moment.
  - Ajoutez et gérez les **photos de chaque produit** (stockées dans `data/media/`, affichées dans le catalogue visuel et intégrées dans les exports Excel).
- **Moteur de Coût Unitaire (`engine/costing.py`) :**
  - Nomenclature en 5 éléments : **Ingrédients (`ING`)**, **Emballages (`EMQ`)**, **Boissons (`BD`)**, **Main-d'Œuvre Directe (`MOD`)** avec facteur social (`1.4738`) et **Frais Généraux (`CIF`)**.
  - Conversion lot → unité avec marge de perte (`precio_con_error = (precio_lote / unidades_lote) * (1 + margen_error)`).
  - Formule commutable : **Marge sur Prix de Vente** (`CPT / (1 - m)`) ou **Markup sur Coût** (`CPT * (1 + m)`).
  - Prorata des charges fixes sur 8 périodicités + calendrier des jours ouvrés (`corregido` : `243` vs `exacto_sheets` : `122`).
- **Livre d'Achats & Kardex CMP (`ui_kardex_compras.py` + `engine/kardex.py`) :**
  - Saisie des achats avec fret, fournisseurs, factures et modes de règlement (`efectivo`, `banco`, `credito`).
  - Grand livre chronologique **CMP**, déduction automatique lors des ventes POS, alertes de rupture, graphiques fournisseurs et synchronisation vers le catalogue.
- **Scénarios & Modèle Coût–Volume–Profit (`ui_escenarios_cvu.py` + `engine/scenarios_cvu.py`) :**
  - Simulation globale ou par ingrédient des variations de **prix (%)** et **quantités (%)**.
  - **Seuil de Rentabilité** uniproduit et multiproduit pondéré (`Mensuel`, `Quinzaine`, `Hebdomadaire`), Marge de Sécurité, `GAO` et courbe CVU.
- **Comptabilité POS (`SistemaContableTab` + `engine/accounting.py`) :**
  - Ventes POS avec sortie automatique de stock Kardex, règlement des frais fixes, soldes d'ouverture et **Journal en Partie Double (`Débit == Crédit`)**.
- **3 États Financiers & Tableau de Bord KPI (`EstadosFinancierosTab`) :**
  - **Compte de Résultat**, **Tableau des Flux de Trésorerie** et **Bilan** équilibré automatiquement (`SUMAS IGUALES = $0.00`), plus **Export Excel 9 feuilles (`engine/storage.py`)**.

---

## Architecture

```mermaid
flowchart LR
    SEED["Données Initiales BARRILAZO<br/>data/seed_barrilazo.json"] --> DB["SQLite + Stockage Médias<br/>engine/storage.py<br/>(data/costeo_barril.db + data/media/)"]
    DB --> COST["Moteur Coûts & Main-d'œuvre<br/>engine/costing.py"]
    DB --> KAR["Kardex Coût Moyen Pondéré<br/>engine/kardex.py"]
    DB --> SCV["Scénarios & CVP<br/>engine/scenarios_cvu.py"]
    KAR --> ACC["Comptabilité & 3 États<br/>engine/accounting.py"]
    DB --> ACC
    COST --> UI["Interface Desktop Tkinter + Matplotlib<br/>desktop_app.py (10 Onglets)"]
    KAR --> UI
    SCV --> UI
    ACC --> UI
```

---

## Les 10 Onglets de l'Application

| # | Onglet | Contenu principal |
|---|---|---|
| 1 | **Tableau de Bord** | KPIs exécutifs + 4 graphiques Matplotlib (Prix vs CPT, Structure, Coûts Fixes, Profit Unitaire) |
| 2 | **Coût (+ Photo)** | Photo du produit, constructeur de recette (`ING/EMQ/BD/MOD/CIF`) et calcul du prix |
| 3 | **Catalogue** | Galerie visuelle avec vignettes + Budget Mensuel des Ventes et Seuil de Rentabilité |
| 4 | **Intrants** | CRUD Ingrédients, Emballages et Boissons avec marge d'erreur |
| 5 | **Main-d'œuvre** | Facteur de charges sociales (`1.4738`), jours ouvrés et coût horaire / par minute |
| 6 | **Coûts Fixes** | Charges fixes proratisées + ventilation par catégorie et taux CIF |
| 7 | **Achats & Kardex** | Livre d'achats avec fret, Kardex CMP et analyse fournisseurs |
| 8 | **Scénarios & CVP** | Simulateur prix/quantité + CVP uniproduit/multiproduit et graphique |
| 9 | **Comptabilité (PDV)** | Ventes PDV, paiements des charges fixes, journal comptable et soldes initiaux |
| 10 | **3 États Fin. & KPI** | Compte de Résultat, Flux de Trésorerie, Bilan, 6 KPIs et 4 graphiques exécutifs |

---

## Démarrage Rapide

```powershell
git clone <URL_DU_DEPOT>
cd calculadora-costos-pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

.\.venv\Scripts\python.exe desktop_app.py
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Documentation & Licence

- [Architecture, Coûts, Main-d'œuvre et Photos (ES)](docs/ARQUITECTURA_COSTEO_Y_BARRIL.md) · [Kardex CMP, Scénarios et CVP (ES)](docs/KARDEX_Y_CVU.md) · [Comptabilité et États Financiers (ES)](docs/CONTABILIDAD_Y_ESTADOS.md) · [Guide Utilisateur (ES)](docs/GUIA_USUARIO.md)
- Distribué sous licence [MIT](LICENSE).
