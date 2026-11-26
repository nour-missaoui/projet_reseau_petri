from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # T5/model.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m
from accessibilite import explorer


def siphon(places):
    return all(
        not any(place in m.post[t] for place in places)
        or any(place in m.pre[t] for place in places)
        for t in m.T
    )


def trappe(places):
    return all(
        not any(place in m.pre[t] for place in places)
        or any(place in m.post[t] for place in places)
        for t in m.T
    )


def enumerer_siphons():
    all_siphons = []
    for mask in range(1, 1 << len(m.P)):
        places = frozenset(
            m.P[i] for i in range(len(m.P)) if mask & (1 << i)
        )
        if siphon(places):
            all_siphons.append(places)
    minimal = [
        candidate for candidate in all_siphons
        if not any(other < candidate for other in all_siphons)
    ]
    minimal.sort(key=lambda s: (len(s), tuple(p for p in m.P if p in s)))
    return all_siphons, minimal


def format_places(places):
    return "{" + ", ".join(p for p in m.P if p in places) + "}"


def main():
    all_siphons, minimal = enumerer_siphons()
    states, _, _ = explorer()
    critical = frozenset({"Tool", "Mem", "A1_TM", "A2_TM"})

    print("=== T5 / T2.3 : SIPHONS ET VERROUS ===")
    print("Sous-ensembles testes :", (1 << len(m.P)) - 1)
    print("Siphons non vides :", len(all_siphons))
    print("Siphons minimaux :", len(minimal))
    for index, places in enumerate(minimal, start=1):
        initial_tokens = sum(m.M0[p] for p in places)
        print(f"S{index} = {format_places(places)} | M0(S{index}) = {initial_tokens}")

    print("\nSiphon des ressources :", format_places(critical))
    print("Definition satisfaite :", siphon(critical))
    print("Minimal :", critical in minimal)
    print("Jetons initiaux :", sum(m.M0[p] for p in critical))
    print(
        "Trappes non vides incluses :",
        sum(
            trappe(set(candidate))
            for size in range(1, len(critical) + 1)
            for candidate in combinations(critical, size)
        ),
    )
    minimum_tokens = min(
        sum(marking[p] for p in critical) for marking in states.values()
    )
    zero_states = sum(
        sum(marking[p] for p in critical) == 0
        for marking in states.values()
    )
    print("Minimum de jetons dans ce siphon sur le graphe :", minimum_tokens)
    print("Marquages accessibles ou il est vide :", zero_states)
    print("T5 / T2.3 TERMINE")


if __name__ == "__main__":
    main()
