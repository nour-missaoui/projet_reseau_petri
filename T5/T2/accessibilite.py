from collections import deque
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # T5/model.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m


def cle(M):
    return tuple(M[p] for p in m.P)


def terminaison_correcte(M):
    return (
        M["Done"] + M["Fail"] == m.K
        and M["Q"] == 0
        and M["Res"] == 0
        and M["A1_idle"] == 1
        and M["A2_idle"] == 1
        and M["A1_Tool"] == 0
        and M["A1_TM"] == 0
        and M["A2_Tool"] == 0
        and M["A2_TM"] == 0
        and M["Tool"] == 1
        and M["Mem"] == 1
    )


def explorer(limite=200000):
    initial = dict(m.M0)
    key_initial = cle(initial)
    states = {key_initial: initial}
    parents = {key_initial: None}
    arcs = []
    queue = deque([key_initial])

    while queue:
        source = queue.popleft()
        marking = states[source]
        for transition in m.T:
            if not m.enabled(marking, transition):
                continue

            next_marking = m.fire(marking, transition)
            destination = cle(next_marking)
            arcs.append((source, transition, destination))
            if destination not in states:
                if len(states) >= limite:
                    raise RuntimeError("Limite de marquages atteinte")
                states[destination] = next_marking
                parents[destination] = (source, transition)
                queue.append(destination)

    return states, arcs, parents


def chemin(parents, target):
    sequence = []
    while parents[target] is not None:
        target, transition = parents[target]
        sequence.append(transition)
    return list(reversed(sequence))


def analyser():
    states, arcs, parents = explorer()
    sources = {source for source, _, _ in arcs}
    sinks = [key for key in states if key not in sources]
    good = [key for key in sinks if terminaison_correcte(states[key])]
    deadlocks = [key for key in sinks if not terminaison_correcte(states[key])]
    bounds = {
        p: max(marking[p] for marking in states.values())
        for p in m.P
    }

    print("=== T5 / T2.1 : GRAPHE D'ACCESSIBILITE ===")
    print("Marquages accessibles :", len(states))
    print("Arcs du graphe :", len(arcs))
    print("Marquages sans successeur :", len(sinks))
    print("Terminaisons correctes :", len(good))
    print("Blocages anormaux :", len(deadlocks))
    print("Borne globale du reseau :", max(bounds.values()))
    print("\nBornes par place :")
    for place, bound in bounds.items():
        print(f"{place:12s} : {bound}")

    if deadlocks:
        target = min(deadlocks, key=lambda key: len(chemin(parents, key)))
        print("\nSequence minimale vers un blocage :")
        print(" -> ".join(chemin(parents, target)))
        print("Marquage bloquant :", states[target])
    else:
        print("\nAucun blocage anormal accessible.")

    assert not deadlocks, "T5 ne doit pas presenter de blocage anormal."
    assert len(sinks) == len(good)
    return states, arcs, parents


if __name__ == "__main__":
    analyser()
