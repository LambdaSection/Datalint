# Rapport de validation réelle (dogfooding) — DataLint

**Date** : 2026-12-30
**Question** : DataLint résout-il un vrai problème de qualité de données, en suivant la stratégie Credibility Acceleration (preuve publique, sans entretiens) ?
**Script reproductible** : `python examples/dogfood_real_data.py`

---

## 1. Pourquoi ce test

La Phase 3 de la roadmap prévoyait initialement 5 entretiens utilisateurs.
Décision du fondateur (2026-12-30) : adopter la stratégie **Credibility Acceleration**
— prouver l'utilité en public en résolvant de vrais problèmes complexes (challenges,
compétitions, benchmarks, rapports reproductibles) plutôt que par des entretiens.
Première preuve : vérifier concrètement si l'outil attrape de vrais défauts de données.

Ce test ne remplace pas une validation marché (personne n'a encore dit qu'il paierait).
Il répond à une question technique mesurable : *sur une vraie base ML sale, DataLint
détecte-t-il les problèmes qu'il promet de détecter, sans faux positif sur une base propre ?*

---

## 2. Dataset réel utilisé

- **Source** : Titanic (public), `https://raw.githubusercontent.com/datasciencedojo/datasets/master/titanic.csv`
- **Taille** : 891 lignes × 12 colonnes
- **SHA256** : `4a437fde05fe5264e1701a7387ac6fb75393772ba38bb2c9c566405af5af4bd7`
- Problèmes connus de ce dataset : `Age` 19,9 % manquant, `Cabin` 77,1 % manquant,
  `Fare`/`Parch`/`SibSp` très asymétriques avec outliers.

---

## 3. Résultat A — `datalint validate` sur le dataset brut

| Validateur | Statut | Constat |
|---|---|---|
| `missing_values` | **failed** | `Age` 19,9 % et `Cabin` 77,1 % manquants |
| `data_types` | passed | types cohérents |
| `outliers` | **warning** | `SibSp` 5,2 %, `Parch` 23,9 %, `Fare` 13,0 % d'outliers |
| `correlations` | passed | pas de paire > 0,95 |
| `constant_columns` | passed | aucune colonne constante |

→ Les vrais défauts connus du dataset sont bien remontés (1 failed, 1 warning), avec
des messages actionnables.

---

## 4. Résultat B — workflow profil : apprendre puis surveiller un batch

Protocole :

1. Retirer `Name`, `Ticket`, `Cabin` (hors scope) et les lignes où `Age` ou `Embarked`
   manquent → **712 lignes propres**.
2. Split aléatoire déterministe (seed 42) : **498 lignes d'entraînement**, **214 en holdout**.
3. `RuleLearner.learn_from_clean_data(train)` → profil statistique.
4. Valider le holdout propre contre le profil → doit passer **sans aucune anomalie**.
5. Injecter un bug réaliste à la fois dans une copie du holdout → doit être détecté.

| Scénario | Attendu | Résultat |
|---|---|---|
| Holdout propre (aucune injection) | PASS | **PASS — score 100 %, 0 anomalie** |
| `age_missing_20pct` (20 % de `Age` manquant) | FAIL | **DÉTECTÉ** — missing ratio 0 % → 19,6 % |
| `sex_unseen_category` (catégorie `unknown`) | FAIL | **DÉTECTÉ** — catégories inconnues 1,4 % |
| `fare_extreme_outlier` (`Fare=5000`) | FAIL | **DÉTECTÉ** — hors range appris `[0, 512.33]` |
| `age_mean_shift_plus12` (`Age + 12 ans`) | FAIL | **DÉTECTÉ** — moyenne décalée + outlier ratio 6,1 % |
| `missing_column_embarked` (colonne supprimée) | FAIL | **DÉTECTÉ** — colonne manquante vs profil |
| `extra_column_promo_code` (colonne inattendue) | FAIL | **DÉTECTÉ** — colonne inattendue |
| `age_wrong_type_text` (`Age` en texte) | FAIL | **DÉTECTÉ** — type attendu numérique, trouvé object |

**Score : 7/7 bugs injectés détectés, 0 faux positif sur le holdout propre.**

---

## 5. Ce que le dogfooding a corrigé dans le produit

Le premier passage sur le holdout propre a produit **1 faux positif** :
`Fare` avait 8,4 % d'outliers dans le holdout contre un seuil codé en dur à 5 %.
`Fare` étant une distribution très asymétrique, ce seuil générait une fausse alerte
sur des données parfaitement valides.

Correction apportée : le profil apprend désormais le **taux d'outliers attendu** de la
colonne (`outlier_ratio`) et la validation autorise une marge binomiale dépendante de
la taille du batch (`expected + max(0.02, 3*sqrt(p(1-p)/n))`). Un profil legacy sans
`outlier_ratio` retombe sur l'ancien seuil de 5 %. Après correction : **0 faux positif**
et les 7 injections restent détectées.

Autres correctifs issus du même passage :
- le mode `--profile` retourne maintenant un **code de sortie 1** en cas de drift (utilisable en CI) ;
- la validation détecte les **colonnes manquantes / inattendues**, les **changements de type**,
  les **hausses de taux de manquants**, les **dérives de moyenne** et les **catégories inconnues** ;
- le JSON de sortie ne pollue plus stdout avec les lignes de log (écrites sur stderr) ;
- un dataset vide est refusé par `MissingValuesValidator` ;
- un gros CSV n'est plus silencieusement transformé en itérateur de chunks incompatible avec `validate`.

---

## 6. Limites et verdict honnête

**Ce qui est prouvé**
- DataLint détecte des défauts réels et des dérives de production réalistes sur un vrai dataset.
- Le workflow apprendre → valider est utilisable en CI (exit codes, JSON/HTML).
- Le dogfooding a permis de trouver et corriger un vrai faux positif algorithmique.

**Ce qui n'est PAS prouvé**
- Que des équipes ML ressentent ce problème assez fort pour installer/adopter/payer l'outil
  (validation marché : signaux d'adoption réels — downloads, issues, étoiles, retours).
- La robustesse sur des datasets plus larges ou très déséquilibrés au-delà de ce scénario.

**Verdict technique** : ✅ DataLint résout un vrai problème de détection de bugs de données
sur ce cas réel. **Verdict marché** : ⏳ inconnu — à mesurer par l'adoption réelle
(PyPI, retours utilisateurs, issues GitHub), conformément à la stratégie Credibility Acceleration.
