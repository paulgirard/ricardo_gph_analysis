

# Replication path


## Setup
### JavaScript
**installer les dépendances JS à ne faire qu'une seule fois**
```
cd scripts

npm i 
De Guillaume ?
npm uninstall sqlite3
npm install sqlite3@latest

```

### Python
Installer « uv » : https://docs.astral.sh/uv/

### Code python signed louvain
`git submodule init     # Enregistre les URLs depuis .gitmodules
git submodule update   # Clone les submodules au commit référencé'

On va le chercher là : https://github.com/lejohnyjohn/signed-louvain


### dependency et common empire  (Guillaume)
`daudin/Pour relations de dépendance.do`
Creates 
`external data/Controls panel/dependency_relations.csv`
And 
`external data/Controls panel/common_empire.csv`
(And the stata versions)


From 
https://github.com/medialab/GeoPolHist/data/GeoPolHist_entities_status_over_time.csv 

### AN (Youssef)
??? Les blocs AN (géographiques) sont faits avec un code + "à la main" pour renseigner le fichier `data_BlocselonAN.csv`

### GeoPolHist_entities in stata
De.... https://github.com/medialab/GeoPolHist/data/GeoPolHist_entities.csv" 
`script/daudin/Pour GeoPolHist_entities.do’
Crée
`external data/GeoPolHist_entities.dta’



## Data generation

### IMF data (YYYY >= 1948 up to 2025) (Youssef)
From:
external data/DoT Direction of Trade (IMF)/dataset_2026-09-10T10_46_06.578468509Z_DEFAULT_INTEGRATION_IMF.STA_IMTS_1.0.0.csv.zip (Comtrade data)
- external data/EXCHANGEPOUND_1948-2026.csv (exchange rates from Lawrence H. Officer, 'Dollar-Pound Exchange Rate From 1791,' MeasuringWorth, 2026.)
- scripts/tablegphdot.xlsx (pour traduction nom FMI vers GPH)

- Youssef uses scripts/Ghallada/MergeIMFRIC.R to create external data/DoT Direction of Trade (IMF)/tradeFlows_YYYY_gravity_CafFob.csv

### Before gravity (Paul) (YYYY < 1939, from 1833)

Salut, j'avais zappé que tu as besoin de la base de données SQLite Ricardo... Elle est un peu relou a construire. Je peux lancer le script ce matin et t'envoyer un lien vers le fichier SQLite. Je te dis quand c'est fait. 
la base sqlite est là : https://nextcloud.ouestware.com/s/sEMXMAn8TYPp2X4

dans scripts/src/configuration.json il ya une variable "parthToRICardoData" qui indique où le script va chercher la base

Le plus simple est de cloner le repo RICardo_data dans un dossier ricardo_data à côté du dossier ricardo_gph_analysis
puis tu bouges la sqlite dnsle dossier sqlite_data


From data in https://github.com/medialab/GeoPolHist and https://github.com/medialab/GeoPolHist/ricardo_data,

Using

`npm run entities
npm run quality_ratio`

Paul creates data/tradeFlows_YYYY_ratios.csv + un fichier de diagnostics ‘tradeGraphsStats_ratios.csv’


### Pour importation flux pré-gravité
« scripts/daudin/Pour importation flux pré-gravité_`CafFob'_`year’.do »

À partir de  « data/tradeFlows_YYYY_ratios.csv »

Donne "data/trade_flows_before_gravity_`CafFob'_`year'.csv/dta »

### Control variables
#### External data and controls
Youssef has a general script for « his » controls: `scripts/Ghallada/Variables de controles.R`

Utilise `data/trade_flows_before_gravity_`CafFob'_`year'.csv/dta’ et external data/BlocselonAN.csv"
Extraction des entités, et genère une matrice carré puis faire les contrôles.


#### Contiguité (Youssef)
De COW :
Correlates of War Project. Direct Contiguity Data, 1816-2016. Version 3.2.

Douglas M. Stinnett, Jaroslav Tir, Philip Schafer, Paul F. Diehl, and Charles Gochman
(2002). "The Correlates of War Project Direct Contiguity Data, Version 3." *Conflict
Management and Peace Science* 19 (2):58-66.

+ script (dans "scripts/Ghallada/Variables de controles.R")

+ travail à la main pour les xxxx

produit `external data/Controls panel/contiguity.csv`

#### Distance
De.... https://github.com/medialab/GeoPolHist/data/GeoPolHist_entities.csv" pour les données de localisation
On peut récupérer les données Wikidata en json. Mais il est affreux. Donc difficile à utiliser pour la contiguité. 
Dans le script "scripts/Ghallada/Variables de controles.R"
Produit `external data/Controls panel/distance.csv’

#### Conflit
De COW + GPH (deux pays sont en conflit si leurs souverains sont en conflit)
Script : le même
Produit `external data/Controls panel/disputes.csv`

#### Alliances
De ATOP 5.1
Produit `external data/Controls panel/alliances.csv`
#### Contiguity manquant
- Produit `external data/Controls panel/na_contig_a_coder.csv`

#### Variables explicatives en stata (Guillaume)
`scripts/daudin/Putting controls in Stata.do`
Crée des .dta dans le dossier Controls panel




### Gravity (Guillaume) (YYYY < 1939)
From:
"data/trade_flows_before_gravity_`CafFob'_`year'.csv/dta »
+
Variables de contrôle





Using `scripts/daudin/Pour gravité.do` (stata), Guillaume creates `results/gravity/gravity_XXXX.csv`-- avec les imputed zero et les échecs (mais pas les « ignore ») et `results/gravity/diag_gravity_XXXX.csv’


### Post-gravity diagnostics
From ‘results/gravity/diag_gravity_XXXX.csv’, using ‘scripts/daudin/Pour graphiques de diagnostique post-gravité.do’
Cela donne des graphiques : `results/gravity/value_share_method.png' et `results/gravity/flows_share_method.png’


## Bloc generation
### Intramax  (Youssef)
À partir de `results/gravity/gravity_XXXX.csv`
En utilisant comme proximité la moyenne des 4  flux
Création des block intramax : scripts/Ghallada/Intramax.R »
- donne results/communities/Intramax
### Louvain (Paul)
#### JS (en premier ; prend un peu de temps)
Utilise `results/gravity/YYYY.csv` et `data/blocks/Intramax/paires_blocs_YYYY.csv`et `external data/data_BlocselonAN.csv`
`npm run louvain-modularity `


#### Python (en second)
cd ./code/src (cd ./scripts/src  ?)
uv run signed_louvain.py
(c’est important d'être dans /src)
#### Résultat (récupère aussi IntraMax)

Crée `results/communities/gph_blocks_by_year/YYYY.csv’ (ie index des blocs)
`results/communities/louvain/YYYY_gephi_lite.json’,
`results/communities/louvain/YYYY.csv’

 

Ce fichier comprend en fait tous les types de block (AN, Intramax, Louvain TIBI ajusté, Louvain TIBI signé) avec les valeurs avec la métrique
+ fichier avec modularité et nombre de blocs par année.
Attention ! Ce fichier ne comprend pas toutes les paires qui commercent.

## Création des paires intra-blocs (Guillaume)

À partir de "results/communities/gph_blocks_by_year/year'.csv", "external data/BlocselonAN.csv" 

Avec `Pour paires intra-bloc.do`

Donne "results/communities/intra_bloc_pairs_YYYY.dta" et "results/communities/intra_bloc_pairs.dta"


## Métriques



### Modularité (Paul) (Mort pour l’instant)
Vient aussi de `npm run louvain-modularity `

**Semble mort**

`results/communities/modularities_by_year.csv’

Que les deux TIBI-rescaled and MaxTrade 
Manque IntraMax et Signed-Louvain
----------------------

### TIBI (Youssef)
À partir de "scripts/Ghallada/RegionalTradeintensityYear.R".
Utilisant `results/communities/gph_blocks_by_year/YYYY.csv’ (ie index des blocs) + `results/gravity/gravity_XXXX.csv` (ie le commerce)

Graphiques pour les 5 méthodes de partition : `results/bloc_study/TIBI/tibi_max_quatre_series.png`, `results/bloc_study/TIBI/tibi_cinq_methodes_quatre_series.png`
### Corrélation (Youssef) (pas encore updaté)
Corrélations avec `scripts/Ghallada/RegionalTradeintensityYear.R` (faire un script différent?)
À partir de `results/communities/gph_blocks_by_year/YYYY.csv’
Cela donne `results/communities/cor_intramax_louvain.csv, corr_intramax_louvain.png`
### Commerce intrabloc (Guillaume)
À partir de "results/communities/intra_bloc_pairs_YYYY.dta" et "results/gravity/gravity_year'.csv"
Avec "scripts/daudin/Pour part commerce intra-bloc.do"
Produit : `results/bloc_study/intra_block_share.csv/dta` et
`results/bloc_study/Intra-block trade share.png`
### Cartes (Youssef)
Cartes avec `scripts/Ghallada/Map year.R`
A partir de
A partir de "external data/GeoPolHist_entities.csv"
A partir de « results/bloc_study/TIBI/paires/paires_yyyy.csv"

Les leaders des blocs sont designés comme ceci suivant le classement des commerces totaux moyens sur la période
en question (1833–1860; 1861–1913; 1914–1938; 1948–1990; 1991–2025)

Pour chaque entité et chaque année, on calcule son commerce total estimé comme ceci :

1) On calcul 4 totaux:
a) Export déclaré (FOB) 
b) Export déclaré par partner (leur caf)
c) Import déclaré (CAF)
d) Import déclaré par partner (leur fob)

2) Avec ces 4 totaux on calcule un export total estimé et import total estimé:
export total estimé = moyenne des deux totaux d’export disponible
import total estimé = moyenne des deux totaux d’import disponible

3) On somme ensuite ces deux export et import estimé:

commerce total estimé = export estimé + import estimé

4) Puis on prends moyenne du commerce total estimé sur la période par entité (dans les années où elles existent):
Puis, par période :

5) On a donc par période un classement des plus membres pour chaque bloc

À faire : Changer les couleurs post-48 (fait)
Rajouter des symboles (fait)
Mettre les toutes petits communautés en gris (2 max)
Faire pour toutes les partitions (fait)

Cela donne cartes/AndersonNorheim/.... et cartes/Intramax/....cartes/Louvain_observe 
cartes/Louvain_tibi 
cartes/Tibi


## Analyse des blocs

### Régressions sur l’appartenance à un bloc (Guillaume)

Prendre l’appartenance AN  comme une variable explicative.

À partir de "results/communities/intra_bloc_pairs_year'.dta", clear" + variables de contrôle

Programme : `scripts/daudin/Pour regression co-appartenance à un bloc.do`
Produit :"` results/block_study/shared_bloc_reg_`var_exp`.csv`"

Et `results/block_study/shared_bloc_reg_`var_exp`.png`
Et `results/block_study/shared_bloc_reg_`var_exp`_`class_type’.png`


### Post-classification gravity
`scripts/daudin/Post-classification gravity.do`

### Stat des marge extensive
#### Creation of BestGuessBilTrade avec les non-rapportés
Using `scripts/daudin/Pour BestGuessBilTrade.do` (stata) à partir de "results/gravity/gravity_year'.csv" Guillaume creates `results/extensive/BestGuessBilTrade_YYYY.csv/dta` and "results/extensive/BestGuessBilTrade.dta"
#### par flows
From : `results/BestGuessBilTrade_YYYY.csv`
Script : `/scripts/daudin/Pour Marge extensive flow stats.do`

Results: 
`results/extensive/stat_Caf/Fob.csv`
`results/extensive/trade_actors_Caf/Fob.png’
`results/extensive/trade_flows_nbr_Caf/Fob.png’
`results/extensive/trade_flows_share_Caf/Fob.png’

#### par paire
From : `results/BestGuessBilTrade_YYYY.csv` + `https://github.com/medialab/GeoPolHist/data/GeoPolHist_entities`(pour labels) + `results/communities/gph_blocks_by_year/YYYY.csv`

Script: `/script/daudin/Pour Marge extensive pair stats.do’

Gives regression tables "results/extensive/ext_reg_model’_`communities’.txt/tex/doc » 









