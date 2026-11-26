from collections import defaultdict, deque
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "T2"))
sys.path.insert(0, str(ROOT / "T3"))
import model as m
import moniteur as sup
from accessibilite import explorer as explorer_initial
from accessibilite import terminaison_correcte


def correct_supervised(marking):
    return terminaison_correcte(marking)


def explore(places, transitions, initial, pre, post, inhib):
    def key(marking):
        return tuple(marking[p] for p in places)

    initial_key = key(initial)
    states = {initial_key: dict(initial)}
    queue = deque([initial_key])
    arcs = []
    parents = {initial_key: None}

    while queue:
        source = queue.popleft()
        marking = states[source]
        for transition in transitions:
            if not all(
                marking[p] >= weight for p, weight in pre[transition].items()
            ):
                continue
            if not all(
                marking[p] < weight
                for p, weight in inhib.get(transition, {}).items()
            ):
                continue

            next_marking = dict(marking)
            for place, weight in pre[transition].items():
                next_marking[place] -= weight
            for place, weight in post[transition].items():
                next_marking[place] += weight
            assert all(value >= 0 for value in next_marking.values())
            destination = key(next_marking)
            arcs.append((source, transition, destination))
            if destination not in states:
                if len(states) >= 200000:
                    raise RuntimeError("Limite de marquages atteinte")
                states[destination] = next_marking
                parents[destination] = (source, transition)
                queue.append(destination)

    sources = {source for source, _, _ in arcs}
    sinks = [state for state in states if state not in sources]
    good = [
        state for state in sinks
        if correct_supervised(states[state])
    ]
    bad = [state for state in sinks if state not in good]
    return {
        "states": states,
        "arcs": arcs,
        "sinks": sinks,
        "good": good,
        "bad": bad,
        "parents": parents,
    }


def safe_coaccessible(graph):
    predecessors = defaultdict(set)
    for source, _, destination in graph["arcs"]:
        predecessors[destination].add(source)
    visited = set(graph["good"])
    queue = deque(graph["good"])
    while queue:
        state = queue.popleft()
        for predecessor in predecessors[state]:
            if predecessor not in visited:
                visited.add(predecessor)
                queue.append(predecessor)
    return visited


def main():
    original = explorer_initial()
    pre_sup = {t: dict(m.pre[t]) for t in m.T}
    post_sup = {t: dict(m.post[t]) for t in m.T}
    for index, transition in enumerate(m.T):
        if int(sup.pre_pc[index]) > 0:
            pre_sup[transition]["pc"] = int(sup.pre_pc[index])
        if int(sup.post_pc[index]) > 0:
            post_sup[transition]["pc"] = int(sup.post_pc[index])

    supervised = explore(
        sup.P_sup,
        sup.T_sup,
        sup.M0_sup_dict,
        pre_sup,
        post_sup,
        m.inhib,
    )

    projected = {
        tuple(marking[place] for place in m.P)
        for marking in supervised["states"].values()
    }
    original_states = set(original[0])
    assert projected <= original_states
    assert len(projected) == len(supervised["states"])

    for marking in supervised["states"].values():
        assert marking["A1_Tool"] + marking["A2_Tool"] + marking["pc"] == sup.b
        assert marking["A1_Tool"] + marking["A2_Tool"] <= sup.b

    original_sources = {source for source, _, _ in original[1]}
    original_good = [
        key for key, marking in original[0].items()
        if key not in original_sources and terminaison_correcte(marking)
    ]
    original_bad = [
        key for key, marking in original[0].items()
        if key not in original_sources and not terminaison_correcte(marking)
    ]
    safe = safe_coaccessible({
        "states": original[0],
        "arcs": original[1],
        "good": original_good,
    })
    projected_safe = projected & safe
    permissivity = len(projected_safe) / len(safe) if safe else 0

    print("=== T5 / T3.4 : VERIFICATION DU RESEAU SUPERVISE ===")
    print(
        f"Reseau initial   : {len(original[0])} marquages, "
        f"{len(original[1])} arcs"
    )
    print(
        f"Reseau supervise : {len(supervised['states'])} marquages, "
        f"{len(supervised['arcs'])} arcs"
    )
    print("Blocages initiaux :", len(original_bad))
    print("Terminaisons supervisees :", len(supervised["good"]))
    print("Blocages supervises :", len(supervised["bad"]))
    print("Projection sans pc :", len(projected), "marquages distincts")
    print("Invariant du moniteur verifie sur tous les marquages.")
    print(f"Marquages surs initiaux : {len(safe)}")
    print(f"Marquages surs conserves : {len(projected_safe)}")
    print(f"Permissivite : {100 * permissivity:.2f} %")
    print("Marquages supervises non coaccessibles :", len(projected - safe))

    assert not supervised["bad"]
    assert projected == original_states
    assert len(projected_safe) == len(safe)
    print("Le moniteur ne retire aucun comportement atteignable.")
    print("T5 / T3.4 TERMINE")


if __name__ == "__main__":
    main()
