from math import gcd
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # T5/model.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m
from accessibilite import explorer


def simplifier(gauche, droite):
    divisor = 0
    for value in tuple(gauche) + tuple(droite):
        divisor = gcd(divisor, abs(int(value)))
    if divisor > 1:
        gauche = tuple(int(value) // divisor for value in gauche)
        droite = tuple(int(value) // divisor for value in droite)
    return tuple(gauche), tuple(droite)


def support(vector):
    return {i for i, value in enumerate(vector) if value != 0}


def semi_flots_minimaux(C, afficher_etapes=True):
    C = np.asarray(C, dtype=int)
    places, transitions = C.shape
    rows = [
        (
            tuple(int(value) for value in C[i]),
            tuple(int(i == k) for k in range(places)),
        )
        for i in range(places)
    ]

    if afficher_etapes:
        print("=== T5 / T2.2 : ALGORITHME DE FARKAS ===")

    for column in range(transitions):
        zero = [row for row in rows if row[0][column] == 0]
        positive = [row for row in rows if row[0][column] > 0]
        negative = [row for row in rows if row[0][column] < 0]
        next_rows = list(zero)
        for pos in positive:
            for neg in negative:
                a = -neg[0][column]
                b = pos[0][column]
                left = tuple(a * x + b * y for x, y in zip(pos[0], neg[0]))
                right = tuple(a * x + b * y for x, y in zip(pos[1], neg[1]))
                next_rows.append(simplifier(left, right))
        rows = list(dict.fromkeys(next_rows))
        assert all(row[0][column] == 0 for row in rows)
        if afficher_etapes:
            print(
                f"Colonne {column + 1:>2} ({m.T[column]:10}) : "
                f"{len(rows):>2} lignes restantes"
            )

    candidates = sorted({row[1] for row in rows if any(row[1])})
    assert all(all(value >= 0 for value in vector) for vector in candidates)
    minimal = [
        vector for vector in candidates
        if not any(support(other) < support(vector) for other in candidates)
    ]
    minimal.sort(key=lambda vector: (sum(vector), vector))
    for vector in minimal:
        assert np.array_equal(
            np.asarray(vector, dtype=int) @ C,
            np.zeros(transitions, dtype=int),
        )
    return minimal


def verifier_sur_graphe(flows):
    states, _, _ = explorer()
    initial = np.array([m.M0[p] for p in m.P], dtype=int)
    for flow in flows:
        vector = np.asarray(flow, dtype=int)
        constant = int(vector @ initial)
        for marking in states.values():
            values = np.array([marking[p] for p in m.P], dtype=int)
            assert int(vector @ values) == constant
    return len(states)


def main():
    _, _, incidence = m.matrices()
    flows = semi_flots_minimaux(incidence)
    initial = np.array([m.M0[p] for p in m.P], dtype=int)

    print("\n=== P-SEMI-FLOTS MINIMAUX ===")
    for index, flow in enumerate(flows, start=1):
        places = [p for p, value in zip(m.P, flow) if value]
        expression = " + ".join(
            f"{value}*{place}" if value != 1 else place
            for place, value in zip(m.P, flow) if value
        )
        constant = int(np.asarray(flow, dtype=int) @ initial)
        print(f"f{index} = {flow}")
        print("Support :", places)
        print(f"Conservation : {expression} = {constant}")

    states_count = verifier_sur_graphe(flows)
    covered = {p for flow in flows for p, value in zip(m.P, flow) if value}
    print(f"\nConservation verifiee sur {states_count} marquages : OK")
    print("Places couvertes :", len(covered), "/", len(m.P))
    print("Places non couvertes :", sorted(set(m.P) - covered))
    print("T5 / T2.2 TERMINE")


if __name__ == "__main__":
    main()
