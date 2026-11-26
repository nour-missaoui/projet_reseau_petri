

import numpy as np

from model import P, T, M0, matrices



Pre, Post, C = matrices()




def afficher_matrice(nom, matrice):

    print(f"\n MATRICE {nom} \n")

    print(f"{'Place':<14}", end="")

    for j in range(len(T)):
        print(f"t{j+1:02d}".rjust(5), end="")

    print()

    for i, p in enumerate(P):

        print(f"{p:<14}", end="")

        for valeur in matrice[i]:
            print(f"{valeur:>5}", end="")

        print()




if __name__ == "__main__":

    print(" MATRICES DU RESEAU DE PETRI ")

    print("\nDimensions :")

    print("Pre  :", Pre.shape)
    print("Post :", Post.shape)
    print("C    :", C.shape)

    print("\nCorrespondance des transitions :")

    for j, t in enumerate(T):
        print(f"t{j+1:02d} = {t}")

    afficher_matrice("PRE", Pre)
    afficher_matrice("POST", Post)
    afficher_matrice("C", C)


    assert np.array_equal(C, Post - Pre)

    print("\nVerification C = Post - Pre : OK")

  

    print("\nMarquage initial M0 :")

    M0_vecteur = np.array(
        [M0[p] for p in P],
        dtype=int
    )

    print(M0_vecteur)


