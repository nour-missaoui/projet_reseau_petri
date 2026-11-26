

import sys
from math import gcd
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "T1"))
import model as m


def simplifier(a, b):
    """Normaliser une ligne entiere primitive sans changer son signe."""
    valeurs = tuple(a) + tuple(b)
    g = 0
    for x in valeurs:
        g = gcd(g, abs(int(x)))
    if g > 1:
        a = tuple(int(x) // g for x in a)
        b = tuple(int(x) // g for x in b)
    return tuple(a), tuple(b)


def support(v):
    return {i for i, x in enumerate(v) if x != 0}


def semi_flots_minimaux(C, afficher_etapes=True):
    """Farkas : chaque ligne est un couple (partie C, partie I)."""
    C = np.asarray(C, dtype=int)
    nb_places, nb_transitions = C.shape

    # A0 = [C | I] : la partie droite enregistre les combinaisons de lignes.
    lignes = [
        (tuple(int(x) for x in C[i]),
         tuple(int(i == k) for k in range(nb_places)))
        for i in range(nb_places)
    ]

    if afficher_etapes:
        print("=== T2.2 : ALGORITHME DE FARKAS ===")
        print(f"A0 = [C | I] : {len(lignes)} lignes, "
              f"{nb_transitions + nb_places} colonnes")

    for j in range(nb_transitions):
        nulles = [r for r in lignes if r[0][j] == 0]
        positives = [r for r in lignes if r[0][j] > 0]
        negatives = [r for r in lignes if r[0][j] < 0]
        nouvelles = list(nulles)

        for p in positives:
            for n in negatives:
                # a*p + b*n annule la colonne j, avec a,b > 0.
                a = -n[0][j]
                b = p[0][j]
                gauche = tuple(a * x + b * y
                               for x, y in zip(p[0], n[0]))
                droite = tuple(a * x + b * y
                               for x, y in zip(p[1], n[1]))
                nouvelles.append(simplifier(gauche, droite))

        # Supprimer les doublons. On ne supprime pas prematurément les supports : les lignes doivent encore etre combinees.
        lignes = list(dict.fromkeys(nouvelles))

        assert all(r[0][j] == 0 for r in lignes)
        if afficher_etapes:
            nom = m.T[j] if j < len(m.T) else f"t{j}"
            print(f"Colonne {j+1:>2} ({nom:10}) : "
                  f"{len(lignes):>2} lignes restantes")

    # Les lignes ont une partie C nulle ; leurs parties I sont
    # des P-semi-flots entiers non negatifs.
    candidats = sorted({r[1] for r in lignes if any(r[1])})
    assert all(all(x >= 0 for x in f) for f in candidats)

    # Retenir seulement les semi-flots a support minimal.
    minimaux = [f for f in candidats
                if not any(support(g) < support(f) for g in candidats)]
    minimaux.sort(key=lambda f: (sum(f), f))

    for f in minimaux:
        assert np.array_equal(np.asarray(f, dtype=int) @ C,
                              np.zeros(nb_transitions, dtype=int))

    return minimaux


def verifier_sur_graphe(flots):
    """Controles independants sur tous les marquages accessibles."""
    from accessibilite import explorer
    vus, _, _ = explorer()
    M0 = np.array([m.M0[p] for p in m.P], dtype=int)
    for f in flots:
        f = np.array(f, dtype=int)
        constante = int(f @ M0)
        for M in vus.values():
            vecteur = np.array([M[p] for p in m.P], dtype=int)
            assert int(f @ vecteur) == constante
    return len(vus)


def main():
    _, _, C = m.matrices()
    flots = semi_flots_minimaux(C)
    M0 = np.array([m.M0[p] for p in m.P], dtype=int)

    print("\n=== P-SEMI-FLOTS MINIMAUX TROUVES ===")
    for i, f in enumerate(flots, start=1):
        places = [p for p, x in zip(m.P, f) if x]
        expression = " + ".join(
            (f"{x}*{p}" if x != 1 else p)
            for p, x in zip(m.P, f) if x
        )
        constante = int(np.array(f, dtype=int) @ M0)
        print(f"\nf{i} = {f}")
        print("Support :", places)
        print(f"Conservation : {expression} = {constante}")
        print("Verification f^T C = 0 : OK")

    nb = verifier_sur_graphe(flots)
    print(f"\nConservation verifiee sur {nb} marquages accessibles : OK")
    couverts = {p for f in flots for p, x in zip(m.P, f) if x > 0}
    print("Places couvertes :", len(couverts), "/", len(m.P))
    print("Places non couvertes :", sorted(set(m.P) - couverts))
    print("\nT2.2 TERMINE - Farkas valide")


if __name__ == "__main__":
    main()
