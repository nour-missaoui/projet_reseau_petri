

import sys
from pathlib import Path
from collections import deque



sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "T1")
)

import model as m



# REPRESENTATION D'UN MARQUAGE

def cle(M):
    """Convertit un marquage en tuple."""
    return tuple(M[p] for p in m.P)



# VERIFICATION DE LA TERMINAISON CORRECTE


def terminaison_correcte(M):

    return (
        M["Done"] + M["Fail"] == m.K
        and M["Q"] == 0
        and M["Res"] == 0
        and M["A1_idle"] == 1
        and M["A2_idle"] == 1
        and M["A1_Tool"] == 0
        and M["A1_TM"] == 0
        and M["A2_Mem"] == 0
        and M["A2_MT"] == 0
        and M["Tool"] == 1
        and M["Mem"] == 1
    )



# CONSTRUCTION DU GRAPHE D'ACCESSIBILITE


def explorer(limite=200000):

    initial = dict(m.M0)
    k0 = cle(initial)

    # Marquages deja rencontres
    vus = {k0: initial}

    # Predecesseur et transition utilisee
    parents = {k0: None}

    # Arcs du graphe
    arcs = []

    # File BFS
    file = deque([k0])

    while file:

        origine = file.popleft()
        M = vus[origine]

        # Examiner chaque transition
        for t in m.T:

            if not m.enabled(M, t):
                continue

            # Tir de la transition
            N = m.fire(M, t)

            destination = cle(N)

            # Ajouter l'arc au graphe
            arcs.append(
                (origine, t, destination)
            )

            # Nouveau marquage
            if destination not in vus:

                if len(vus) >= limite:
                    raise RuntimeError(
                        "Limite de marquages atteinte"
                    )

                vus[destination] = N

                parents[destination] = (
                    origine, t
                )

                file.append(destination)

    return vus, arcs, parents



# RECONSTRUCTION D'UNE SEQUENCE DE TIRS


def chemin(parents, cible):

    sequence = []

    while parents[cible] is not None:

        cible, t = parents[cible]

        sequence.append(t)

    return list(reversed(sequence))



# ANALYSE DES MARQUAGES


def analyser():

    vus, arcs, parents = explorer()

    # Marquages possedant un successeur
    sources = {
        origine
        for origine, _, _ in arcs
    }

    # Marquages sans successeur
    puits = [
        k for k in vus
        if k not in sources
    ]

    # Terminaisons correctes
    bonnes = [
        k for k in puits
        if terminaison_correcte(vus[k])
    ]

    # Blocages anormaux
    blocages = [
        k for k in puits
        if not terminaison_correcte(vus[k])
    ]

    # Bornes de chaque place
    bornes = {
        p: max(M[p] for M in vus.values())
        for p in m.P
    }

 
    # AFFICHAGE DES RESULTATS
   

    print(" GRAPHE D'ACCESSIBILITE")

    print("Marquages accessibles :", len(vus))
    print("Arcs du graphe :", len(arcs))
    print("Marquages sans successeur :", len(puits))
    print("Terminaisons correctes :", len(bonnes))
    print("Blocages anormaux :", len(blocages))

    print(
        "Borne globale du reseau :",
        max(bornes.values())
    )

    print("\nBornes par place :")
    for p, borne in bornes.items():
        print(f"{p:12s} : {borne}")

  
    # SEQUENCE MINIMALE VERS UN BLOCAGE
   

    if blocages:

        cible = min(
            blocages,
            key=lambda k: len(chemin(parents, k))
        )

        seq = chemin(parents, cible)

        print("\nSequence minimale vers un blocage :")
        print(" -> ".join(seq))

        print("Longueur :", len(seq))

        print("\nMarquage bloquant :")

        for p, valeur in vus[cible].items():
            if valeur > 0:
                print(f"{p} = {valeur}")

    return vus, arcs, parents



# 7. EXECUTION


if __name__ == "__main__":
    analyser()
