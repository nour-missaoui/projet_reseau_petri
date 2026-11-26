# Vérifier et superviser un workflow d'agents LLM par réseaux de Petri

Mini-projet MAS (Modélisation et Analyse des Systèmes), MR2 GL, ISI.
Tesnim Dhouib et Nour Missaoui. Enseignante : Dr Wafa Karoui.

## Le travail en bref

Deux agents LLM (A1, A2) traitent k = 3 tâches en partageant deux ressources, **Tool** et **Mem**, sous un budget de reprises (r = 1). Le workflow est modélisé par un réseau de Petri avec un arc inhibiteur : 13 places, 9 transitions.

- **T1, modèle** : matrices Pré/Post/C, marquage initial, simulateur.
- **T2, diagnostic** : graphe d'accessibilité (101 marquages, 202 arcs). Il contient 5 blocages : A1 tient Tool et attend Mem, pendant que A2 tient Mem et attend Tool. Le plus court apparaît après 2 tirs (`a1_tool`, `a2_mem`). Calcul des P-semi-flots (Farkas) et des siphons : le siphon {A1_TM, A2_MT, Tool, Mem} se vide dans chaque blocage.
- **T3, supervision** : une place moniteur impose M(A1_Tool) + M(A2_Mem) ≤ 1. Le superviseur est admissible, supprime les 5 blocages (94 marquages, 184 arcs) et a une permissivité de 100 %.
- **T4, performance** : graphe d'événements temporisé (durées 3, 4, 6), temps de cycle λ(k) = max(6, 13/k), débit saturé à k = 3.
- **T5, variante** : A1 et A2 prennent tous deux Tool puis Mem. Le blocage disparaît (94 marquages, 184 arcs, 0 blocage), T2 et T3 sont refaits dans `T5/T2` et `T5/T3`, et le moniteur devient redondant.

## Installation

Python 3.10 ou plus récent, avec Tkinter (inclus dans l'installateur officiel de Python pour Windows).

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Lancer le code

Toutes les commandes se lancent depuis la racine du projet.

| Étape | Commande | Résultat |
| --- | --- | --- |
| T1 | `python T1/matrices.py` | matrices Pré, Post, C et M0 |
| T1 | `python T1/interface.py` | simulateur graphique du réseau de base |
| T2 | `python T2/accessibilite.py` | marquages, arcs, blocages, chemin minimal |
| T2 | `python T2/invariants.py` | P-semi-flots |
| T2 | `python T2/siphons.py` | siphons et siphon critique |
| T2 | `python T2/graphe_accessibilite.py` | graphe d'accessibilité interactif |
| T3 | `python T3/moniteur.py` | contrainte, place moniteur, admissibilité |
| T3 | `python T3/verification.py` | réseau supervisé, permissivité |
| T3 | `python T3/interface_moniteur.py` | réseau supervisé graphique |
| T4 | `python T4/Performances.py` | dates de tir (k = 2) et courbe λ(k) |
| T4 | `python T4/interface_performance.py` | simulation interactive (`--test` : vérification sans fenêtre) |
| T5 | `python T5/interface.py` | simulateur de la variante |
| T5 | `python T5/T2/accessibilite.py`, `invariants.py`, `siphons.py`, `graphe_accessibilite.py` | diagnostic de la variante |
| T5 | `python T5/T3/moniteur.py`, `verification.py`, `interface_moniteur.py` | supervision de la variante |
| Contrôle | `python verification_independante.py` | recalcul indépendant des résultats |

Avec l'environnement virtuel, remplacer `python` par `.\.venv\Scripts\python.exe`. Dans les fenêtres graphiques, la molette zoome et les flèches ← / → changent de marquage.

## Organisation

```
T1/                     modèle de base et simulateur
T2/                     diagnostic du cas de base
T3/                     supervision du cas de base
T4/                     performance (graphe d'événements temporisé)
T5/                     variante « Tool puis Mem » (voir T5/README.md)
verification_independante.py   recalcul indépendant des résultats
Rapport_MiniProjet_MAS.pdf     rapport
Fiche_Lecture_E3.pdf, Fiche_Lecture_E4.pdf   fiches de lecture
Presentation_MiniProjet_MAS.pptx             exposé
requirements.txt        dépendances (NumPy, Matplotlib)
```

T1 à T4 décrivent le cas de base et ne sont pas modifiés par la variante T5.
