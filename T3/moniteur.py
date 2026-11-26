"""T3.1–T3.3 : contrainte, construction du moniteur et admissibilite.

A executer depuis la racine du projet : python T3/moniteur.py
Depend du fichier T1/model.py du modele INITIAL (A2 : Mem puis Tool).
"""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "T1"))
import model as m


# T3.1 : DEFINIR ET VERIFIER LA CONTRAINTE DE SECURITE

Pre, Post, C = m.matrices()
M0 = np.array([m.M0[p] for p in m.P], dtype=int)

# M(A1_Tool) + M(A2_Mem) <= 1
ell = np.zeros(len(m.P), dtype=int)
ell[m.P.index("A1_Tool")] = 1
ell[m.P.index("A2_Mem")] = 1
b = 1

valeur_initiale = int(ell @ M0)
assert valeur_initiale <= b, "Contrainte violee au marquage initial"

# delta[j] = variation de la quantite surveillee quand t_j tire.
delta = ell @ C


# T3.2 : CONSTRUIRE LA PLACE MONITEUR pc

# Une transition qui augmente la quantite surveillee consomme pc.
# Une transition qui la diminue restitue pc.
pre_pc = np.maximum(delta, 0).astype(int)
post_pc = np.maximum(-delta, 0).astype(int)
M0_pc = int(b - valeur_initiale)

P_sup = list(m.P) + ["pc"]
T_sup = list(m.T)
Pre_sup = np.vstack((Pre, pre_pc))
Post_sup = np.vstack((Post, post_pc))
C_sup = Post_sup - Pre_sup
M0_sup = np.append(M0, M0_pc)
M0_sup_dict = {p: int(M0_sup[i]) for i, p in enumerate(P_sup)}

# Preuves algébriques de la construction.
assert M0_pc >= 0
assert np.array_equal(C_sup[-1, :], -delta)
f_sup = np.append(ell, 1)
assert np.array_equal(f_sup @ C_sup, np.zeros(len(T_sup), dtype=int))
assert int(f_sup @ M0_sup) == b


# T3.3 : VERIFIER L'ADMISSIBILITE

Tc = {"a1_tool", "a2_mem"}  # transitions controlables
Tu = set(m.T) - Tc          # transitions incontrôlables
assert Tc <= set(m.T)
assert Tc.isdisjoint(Tu) and Tc | Tu == set(m.T)


def verifier_admissibilite():
    """Condition suffisante ici : delta(t) <= 0 pour tout t dans Tu."""
    resultats = {}
    for j, t in enumerate(m.T):
        if t in Tu:
            variation = int(delta[j])
            resultats[t] = {
                "variation": variation,
                "conforme": variation <= 0,
            }
    return all(info["conforme"] for info in resultats.values()), resultats


def afficher_resultats():
    print("=== T3.1 : CONTRAINTE DE SUPERVISION ===")
    print("Contrainte : M(A1_Tool) + M(A2_Mem) <= 1")
    print("ell =", ell)
    print("b =", b)
    print("ell^T M0 =", valeur_initiale)
    print("Variations ell^T C :")
    for t, d in zip(m.T, delta):
        print(f"  {t:12s} : {int(d):+d}")
    print("T3.1 VALIDE : contrainte respectee initialement\n")

    print("=== T3.2 : CONSTRUCTION DU MONITEUR ===")
    print("Pre(pc,t) =", pre_pc)
    print("Post(pc,t) =", post_pc)
    print("Marquage initial M0(pc) =", M0_pc)
    print("Arcs du moniteur :")
    for j, t in enumerate(T_sup):
        if pre_pc[j]:
            print(f"  pc -> {t} : poids {pre_pc[j]}")
        if post_pc[j]:
            print(f"  {t} -> pc : poids {post_pc[j]}")
    print(f"Places : {len(P_sup)} | Transitions : {len(T_sup)}")
    print("Dimensions de Pre_sup, Post_sup et C_sup :", Pre_sup.shape)
    print("Invariant : M(A1_Tool) + M(A2_Mem) + M(pc) = 1")
    print("T3.2 VALIDE : construction et invariant verifies\n")

    print("=== T3.3 : ADMISSIBILITE ===")
    print("Tc =", sorted(Tc))
    print("Tu =", [t for t in m.T if t in Tu])
    admissible, resultats = verifier_admissibilite()
    for t in m.T:
        if t in Tu:
            d = resultats[t]
            print(f"  {t:12s} : {d['variation']:+d} | conforme={d['conforme']}")
    assert admissible, "Superviseur non admissible pour cette partition Tc/Tu"
    print("T3.3 VALIDE : superviseur admissible")
    print("\nT3.1, T3.2 ET T3.3 : TOUS LES TESTS REUSSIS")


if __name__ == "__main__":
    afficher_resultats()
