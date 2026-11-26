from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # T5/model.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m


Pre, Post, C = m.matrices()
M0 = np.array([m.M0[p] for p in m.P], dtype=int)

# La capacite unitaire de Tool impose deja cette contrainte.
ell = np.zeros(len(m.P), dtype=int)
ell[m.P.index("A1_Tool")] = 1
ell[m.P.index("A2_Tool")] = 1
b = 1
initial_value = int(ell @ M0)
assert initial_value <= b
delta = ell @ C

# Construire la place de controle pc pour ell M <= b.
pre_pc = np.maximum(delta, 0).astype(int)
post_pc = np.maximum(-delta, 0).astype(int)
M0_pc = int(b - initial_value)
P_sup = list(m.P) + ["pc"]
T_sup = list(m.T)
Pre_sup = np.vstack((Pre, pre_pc))
Post_sup = np.vstack((Post, post_pc))
C_sup = Post_sup - Pre_sup
M0_sup = np.append(M0, M0_pc)
M0_sup_dict = {p: int(M0_sup[i]) for i, p in enumerate(P_sup)}

assert np.array_equal(C_sup[-1, :], -delta)
f_sup = np.append(ell, 1)
assert np.array_equal(f_sup @ C_sup, np.zeros(len(T_sup), dtype=int))
assert int(f_sup @ M0_sup) == b

Tc = {"a1_tool", "a2_tool"}
Tu = set(m.T) - Tc
assert Tc <= set(m.T)
assert Tc.isdisjoint(Tu) and Tc | Tu == set(m.T)


def verifier_admissibilite():
    results = {}
    for index, transition in enumerate(m.T):
        if transition in Tu:
            variation = int(delta[index])
            results[transition] = {
                "variation": variation,
                "conforme": variation <= 0,
            }
    return all(item["conforme"] for item in results.values()), results


def afficher_resultats():
    print("=== T5 / T3.1 : CONTRAINTE ===")
    print("Contrainte : M(A1_Tool) + M(A2_Tool) <= 1")
    print("ell^T M0 =", initial_value, "| b =", b)
    print("Variations ell^T C :")
    for transition, variation in zip(m.T, delta):
        print(f"  {transition:12s} : {int(variation):+d}")

    print("\n=== T5 / T3.2 : PLACE MONITEUR ===")
    print("Pre(pc,t) =", pre_pc)
    print("Post(pc,t) =", post_pc)
    print("M0(pc) =", M0_pc)
    print(
        "Invariant : M(A1_Tool) + M(A2_Tool) + M(pc) =",
        b,
    )
    print("Le moniteur duplique la capacite unitaire de Tool.")

    print("\n=== T5 / T3.3 : ADMISSIBILITE ===")
    print("Tc =", sorted(Tc))
    print("Tu =", [transition for transition in m.T if transition in Tu])
    admissible, results = verifier_admissibilite()
    for transition in m.T:
        if transition in results:
            item = results[transition]
            print(
                f"  {transition:12s} : {item['variation']:+d} "
                f"| conforme={item['conforme']}"
            )
    assert admissible, "Superviseur non admissible."
    print("Superviseur admissible : OK")


if __name__ == "__main__":
    afficher_resultats()
