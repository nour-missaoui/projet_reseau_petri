
from pathlib import Path
import sys
from itertools import combinations



RACINE = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(RACINE / "T1"))
sys.path.insert(0, str(RACINE / "T2"))

import model as m
from accessibilite import explorer, chemin, terminaison_correcte



# VERIFICATION DE LA DEFINITION D'UN SIPHON


def siphon(S):
    
    #Un ensemble S est un siphon si toute transition qui produit un jeton dans S consomme egalement au moins un jeton de S.
    

    return all(
        not any(p in m.post[t] for p in S)
        or any(p in m.pre[t] for p in S)
        for t in m.T
    )



# VERIFICATION DE LA DEFINITION D'UNE TRAPPE


def trappe(S):

    #Un ensemble S est une trappe si toute transition qui consomme un jeton dans S produit egalement au moins un jeton dans S.


    return all(
        not any(p in m.pre[t] for p in S)
        or any(p in m.post[t] for p in S)
        for t in m.T
    )


# ENUMERATION DES SIPHONS


def enumerer_siphons():
    """
    Tester tous les sous-ensembles non vides des places.

    Nombre de sous-ensembles :
        2^|P| - 1

    Avec 13 places :
        2^13 - 1 = 8191

    Retourne :
        tous     : ensemble des siphons trouves
        minimaux : siphons minimaux en support
    """

    P = m.P
    tous = []

    # Generer tous les sous-ensembles non vides
    for masque in range(1, 1 << len(P)):

        S = frozenset(
            P[i]
            for i in range(len(P))
            if masque & (1 << i)
        )

        # Verifier la definition d'un siphon
        if siphon(S):
            tous.append(S)

    # Conserver uniquement les siphons minimaux
    minimaux = [
        S
        for S in tous
        if not any(U < S for U in tous)
    ]

    # Trier les siphons pour avoir un affichage stable
    minimaux.sort(
        key=lambda S: (
            len(S),
            tuple(p for p in m.P if p in S)
        )
    )

    return tous, minimaux



# CALCUL DU NOMBRE DE JETONS DANS UN ENSEMBLE


def contenu(M, S):
    """
    Calculer le nombre total de jetons presents
    dans les places de S pour le marquage M.
    """

    return sum(M[p] for p in S)



#  AFFICHAGE DES PLACES


def format_places(S):

    #Afficher les places d'un ensemble 

    return "{" + ", ".join(
        p for p in m.P if p in S
    ) + "}"



# VERIFICATION DU RESULTAT DE L'EXPLORATION


def verifier_exploration(vus, arcs, parents):
  
    # Verifier que les donnees retournees par explorer()   respectent la structure attendue.


    if not isinstance(vus, dict):
        raise TypeError(
            "explorer() doit retourner un dictionnaire "
            "de marquages comme premier resultat."
        )

    if not isinstance(arcs, (list, tuple)):
        raise TypeError(
            "explorer() doit retourner une liste ou "
            "un tuple d'arcs comme deuxieme resultat."
        )

    if not isinstance(parents, dict):
        raise TypeError(
            "explorer() doit retourner un dictionnaire "
            "de parents comme troisieme resultat."
        )

    # Verifier les marquages
    for cle, M in vus.items():

        if not isinstance(M, dict):
            raise TypeError(
                f"Marquage invalide pour la cle {cle}."
            )

        if not all(p in M for p in m.P):
            raise ValueError(
                "Un marquage ne contient pas toutes les places."
            )

    # Verifier le format des arcs
    for arc in arcs:

        if len(arc) != 3:
            raise ValueError(
                "Chaque arc doit contenir "
                "(source, transition, destination)."
            )

        source, transition, destination = arc

        if source not in vus or destination not in vus:
            raise ValueError(
                "Un arc reference un marquage inconnu."
            )

        if transition not in m.T:
            raise ValueError(
                f"Transition inconnue dans les arcs : {transition}"
            )

    return True



# DIAGNOSTIC COMPLET DES SIPHONS

def diagnostic():

   
    # ETAPE 1 : CALCULER TOUS LES SIPHONS
  

    tous, minimaux = enumerer_siphons()

    
    # ETAPE 2 : CONSTRUIRE LE GRAPHE D'ACCESSIBILITE
   

    vus, arcs, parents = explorer()

    # Verifier la structure des donnees
    verifier_exploration(vus, arcs, parents)

    # Marquages ayant au moins un successeur
    sources = {
        source
        for source, _, _ in arcs
    }

    # Marquages sans successeur qui ne sont pas
    # des terminaisons correctes
    blocages = [
        k
        for k, M in vus.items()
        if k not in sources
        and not terminaison_correcte(M)
    ]

   
    # ETAPE 3 : AFFICHER LES RESULTATS GENERAUX
   

    print(" SIPHONS / VERROUS ")

    print("Places :", len(m.P))
    print("Transitions :", len(m.T))

    print(
        "Sous-ensembles non vides testes :",
        (1 << len(m.P)) - 1
    )

    print("Siphons non vides :", len(tous))
    print("Siphons minimaux :", len(minimaux))

    # ETAPE 4 : AFFICHER LES SIPHONS MINIMAUX
   

    print("\n SIPHONS MINIMAUX ")

    for i, S in enumerate(minimaux, 1):

        print(
            f"S{i} = {format_places(S)} "
            f"| M0(S{i}) = {contenu(m.M0, S)}"
        )

  
    # ETAPE 5 : ETUDIER LE SIPHON CRITIQUE


    critique = frozenset({
        "Tool",
        "Mem",
        "A1_TM",
        "A2_MT"
    })

    assert critique in minimaux, (
        "Le siphon critique attendu n'a pas ete trouve."
    )

    print("\n  SIPHON CRITIQUE DES RESSOURCES ")

    print("S* =", format_places(critique))

    print(
        "Definition du siphon verifiee :",
        siphon(critique)
    )

    print(
        "Jetons initiaux M0(S*) =",
        contenu(m.M0, critique)
    )

   
    # ETAPE 6 : RECHERCHER LES TRAPPES INCLUSES DANS S*
   

    trappes_incluses = []

    for taille in range(1, len(critique) + 1):

        for T in combinations(critique, taille):

            ensemble = set(T)

            if trappe(ensemble):
                trappes_incluses.append(ensemble)

    print(
        "Trappes non vides contenues dans S* :",
        len(trappes_incluses)
    )

    
    # ETAPE 7 : ANALYSER LES MARQUAGES BLOQUANTS
    

    print("\n=== MARQUAGES BLOQUANTS ===")

    print(
        "Nombre de blocages anormaux :",
        len(blocages)
    )

    for j, k in enumerate(blocages, 1):

        M = vus[k]

        # Sequence de tirs conduisant au blocage
        sequence = chemin(parents, k)

        # Trouver les siphons initialement marques
        # qui deviennent vides dans le blocage
        siphons_vides = [
            S
            for S in minimaux
            if contenu(m.M0, S) > 0
            and contenu(M, S) == 0
        ]

        print(
            f"\nBlocage {j} "
            f"| longueur BFS = {len(sequence)} "
            f"| S* vide = {contenu(M, critique) == 0}"
        )

        print(
            "  Places marquees :",
            {
                p: n
                for p, n in M.items()
                if n
            }
        )

        print(
            "  Siphons minimaux devenus vides :",
            [
                format_places(S)
                for S in siphons_vides
            ]
        )

 
    # ETAPE 8 : VERIFIER LES RESULTATS DES BLOCAGES
    

    assert len(blocages) == 5, (
        "Le modele initial devrait avoir cinq blocages."
    )

    assert all(
        contenu(vus[k], critique) == 0
        for k in blocages
    ), (
        "Le siphon critique n'est pas vide "
        "dans tous les blocages."
    )

    # ETAPE 9 : TROUVER LA SEQUENCE MINIMALE
    
    plus_court = min(
        blocages,
        key=lambda k: len(chemin(parents, k))
    )

    seq = chemin(parents, plus_court)

    print("\n=== SEQUENCE MINIMALE ET VIDAGE ===")

    M = dict(m.M0)

    print(
        "M0 | S* =",
        contenu(M, critique)
    )

    for t in seq:

        M = m.fire(M, t)

        print(
            t,
            "| S* =",
            contenu(M, critique),
            "|",
            {
                p: v
                for p, v in M.items()
                if v
            }
        )

    # Verifier le marquage final
    assert M == vus[plus_court]

    # Verifier la longueur minimale
    assert len(seq) == 2, (
        "La sequence minimale devrait contenir deux tirs."
    )

    # Accepter les deux ordres de tirs possibles
    assert set(seq) == {
        "a1_tool",
        "a2_mem"
    }, (
        "La sequence minimale devrait correspondre "
        "aux deux acquisitions dangereuses."
    )

    print(
        "\nT2.3 VALIDE : "
        "le siphon des ressources se vide au blocage."
    )



if __name__ == "__main__":
    diagnostic()
