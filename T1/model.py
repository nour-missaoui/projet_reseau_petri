

import numpy as np


K = 3
R = 1


P = [
    "Q",
    "A1_idle",
    "A1_Tool",
    "A1_TM",
    "A2_idle",
    "A2_Mem",
    "A2_MT",
    "Tool",
    "Mem",
    "Res",
    "Bud",
    "Done",
    "Fail"
]


T = [
    "a1_tool",
    "a1_mem",
    "a1_fin",
    "a2_mem",
    "a2_tool",
    "a2_fin",
    "v_accept",
    "v_retry",
    "v_abandon"
]


pre = {
    "a1_tool": {
        "Q": 1,
        "A1_idle": 1,
        "Tool": 1
    },

    "a1_mem": {
        "A1_Tool": 1,
        "Mem": 1
    },

    "a1_fin": {
        "A1_TM": 1
    },

    "a2_mem": {
        "Q": 1,
        "A2_idle": 1,
        "Mem": 1
    },

    "a2_tool": {
        "A2_Mem": 1,
        "Tool": 1
    },

    "a2_fin": {
        "A2_MT": 1
    },

    "v_accept": {
        "Res": 1
    },

    "v_retry": {
        "Res": 1,
        "Bud": 1
    },

    "v_abandon": {
        "Res": 1
    }
}


post = {
    "a1_tool": {
        "A1_Tool": 1
    },

    "a1_mem": {
        "A1_TM": 1
    },

    "a1_fin": {
        "A1_idle": 1,
        "Tool": 1,
        "Mem": 1,
        "Res": 1
    },

    "a2_mem": {
        "A2_Mem": 1
    },

    "a2_tool": {
        "A2_MT": 1
    },

    "a2_fin": {
        "A2_idle": 1,
        "Tool": 1,
        "Mem": 1,
        "Res": 1
    },

    "v_accept": {
        "Done": 1
    },

    "v_retry": {
        "Q": 1
    },

    "v_abandon": {
        "Fail": 1
    }
}


inhib = {
    "v_abandon": {
        "Bud": 1
    }
}


M0 = {p: 0 for p in P}

M0.update({
    "Q": K,
    "A1_idle": 1,
    "A2_idle": 1,
    "Tool": 1,
    "Mem": 1,
    "Bud": R
})


def matrices():

    Pre = np.zeros(
        (len(P), len(T)),
        dtype=int
    )

    Post = np.zeros(
        (len(P), len(T)),
        dtype=int
    )

    for j, t in enumerate(T):

        for p, w in pre[t].items():
            i = P.index(p)
            Pre[i, j] = w

        for p, w in post[t].items():
            i = P.index(p)
            Post[i, j] = w

    C = Post - Pre

    return Pre, Post, C


# Est-ce que la transition t peut être exécutée
def enabled(M, t):
    """
    Une transition est sensibilisee si :
    - les arcs ordinaires disposent des jetons requis.
    - les conditions des arcs inhibiteurs sont satisfaites.
    """

    if t not in T:
        raise ValueError(f"Transition inconnue : {t}")

    conditions_pre = all(
        M[p] >= w
        for p, w in pre[t].items()
    )

    conditions_inhib = all(
        M[p] < w
        for p, w in inhib.get(t, {}).items()
    )

    return conditions_pre and conditions_inhib


# exécuter une transition et calculer le nouveau marquage.
def fire(M, t):
    """
    Regle de tir :
    M' = M - Pre(:,t) + Post(:,t)
    """

    if not enabled(M, t):
        raise ValueError(
            f"Transition non sensibilisee : {t}"
        )

    N = dict(M)

    
    for p, w in pre[t].items():
        N[p] -= w

   
    for p, w in post[t].items():
        N[p] += w

    return N

if __name__ == "__main__":

    print("=== RESEAU DE PETRI INITIAL ===")

    print("\nParametres :")
    print("k =", K)
    print("r =", R)

    print("\nNombre de places :", len(P))
    print("Nombre de transitions :", len(T))

    print("\nPlaces :")
    for p in P:
        print(" -", p)

    print("\nTransitions :")
    for t in T:
        print(" -", t)

    print("\nMarquage initial M0 :")
    for p in P:
        print(f"{p:12s} = {M0[p]}")

    print("\nArc inhibiteur :")
    print(inhib)

    print("\nTransitions sensibilisees en M0 :")

    for t in T:
        if enabled(M0, t):
            print(" -", t)
