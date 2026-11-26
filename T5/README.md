# T5 — Autre ordre d'acquisition : A1 et A2 prennent Tool puis Mem

## Variante

Dans le modèle de base, A1 acquiert Tool puis Mem, tandis qu'A2 acquiert
Mem puis Tool. T5 conserve les mêmes ressources, tâches, budget, transitions
de fin et transitions de décision, mais A2 acquiert désormais Tool puis Mem.
Les places `A2_Mem` et `A2_MT` sont renommées `A2_Tool` et `A2_TM`.

Le modèle de T5 dérive les paramètres communs (K, R et arcs inchangés) du
modèle T1; seuls les arcs d'acquisition d'A2 et ses noms de places changent.
Le modèle T1 n'est pas modifié.

## Organisation

```
T5/
  model.py              modèle de la variante (dérivé de T1, T1 non modifié)
  interface.py          simulateur Tkinter de la variante
  T2/                   diagnostic de la variante
    accessibilite.py, invariants.py, siphons.py, graphe_accessibilite.py
  T3/                   supervision de la variante
    moniteur.py, verification.py, interface_moniteur.py
```

T1, T2, T3 et T4 du cas de base ne sont pas modifiés.

## Diagnostic T2 (dossier T5/T2)

Depuis la racine `projet_reseau_petri`, lancer :

```powershell
.\.venv\Scripts\python.exe .\T5\T2\accessibilite.py
.\.venv\Scripts\python.exe .\T5\T2\invariants.py
.\.venv\Scripts\python.exe .\T5\T2\siphons.py
.\.venv\Scripts\python.exe .\T5\T2\graphe_accessibilite.py
```

`graphe_accessibilite.py` dessine le graphe d'accessibilité de la variante
(94 marquages, 184 arcs) : la disparition du blocage se vérifie sur le graphe
(aucun marquage rouge, 5 terminaisons correctes seulement).

Le graphe vérifie les marquages terminaux et échoue explicitement si un
blocage anormal est trouvé. Les deux autres scripts calculent les
P-semi-flots et les siphons sur le même modèle T5.

## Interface graphique

```powershell
.\.venv\Scripts\python.exe .\T5\interface.py
```

La fenêtre permet de tirer manuellement une transition (clic sur une
transition verte), d'exécuter un pas aléatoire ou une simulation automatique,
d'annuler un tir et de modifier `k` et `r`. Les boutons Diagnostic T2 et
Supervision T3 affichent leurs résultats dans le journal de la fenêtre.
Fermer la fenêtre arrête l'exécution automatique.

Résultats vérifiés : 94 marquages, 184 arcs et 5 marquages terminaux,
tous corrects; aucun blocage anormal. Le cas de base avait 101 marquages,
202 arcs et 5 blocages anormaux. T5 a 6 siphons minimaux (contre 7 dans le
cas de base). Le siphon des ressources `{A1_TM, A2_TM, Tool, Mem}` existe,
mais n'est plus minimal et ne se vide dans aucun marquage accessible
(minimum d'un jeton).

## Supervision T3 (dossier T5/T3)

```powershell
.\.venv\Scripts\python.exe .\T5\T3\moniteur.py
.\.venv\Scripts\python.exe .\T5\T3\verification.py
.\.venv\Scripts\python.exe .\T5\T3\interface_moniteur.py
```

La contrainte vérifiée est
`M(A1_Tool) + M(A2_Tool) <= 1`. Elle est déjà imposée par la place partagée
Tool, de capacité unitaire. Le moniteur de T5 rend cette redondance explicite;
la vérification T3.4 confirme qu'il ne supprime aucun marquage ni comportement.
Dans le cas de base, T3.4 réduit le graphe de 101 à 94 marquages
(202 à 184 arcs) et supprime ses 5 blocages. Dans T5, le graphe reste à
94 marquages et 184 arcs, sans blocage avant ou après supervision; la
permissivité est de 100 %.

## T4 et comparaison avec le cas de base

Les scripts T4 actuels décrivent un autre modèle temporisé
(planification, exécution, vérification; durées 3, 4 et 6). Ils ne référencent
pas les acquisitions Tool/Mem de T1/T5 : leurs résultats ne sont donc pas
modifiés par cette variante. Pour les revalider :

```powershell
.\.venv\Scripts\python.exe .\T4\interface_performance.py --test
```

Le test T4 passe. Les résultats restent `lambda(k) = max(6, 13/k)`,
`lambda(3) = 6`, un débit maximal de `1/6` tâche par unité de temps, et
une saturation à `k = 3`. Pour `k = 2`, `lambda = 6.5`.

Sur le graphe de base, T2 trouve 101 marquages accessibles, 202 arcs et
5 blocages anormaux; le plus court apparaît après `a1_tool -> a2_mem`.
Dans T5, les deux agents demandent Tool avant Mem : l'un ne peut donc pas
tenir Mem pendant que l'autre attend Tool. L'acquisition circulaire disparaît,
et T2/T3 quantifient le nouveau graphe. Le superviseur T3 qui supprimait les
blocages du cas de base devient ici redondant.
