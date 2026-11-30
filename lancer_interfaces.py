"""Lance toutes les interfaces graphiques du projet en une seule commande.

Chaque interface est démarrée dans son propre processus Python, depuis la
racine du projet : les boucles Tkinter et Matplotlib ne se gênent donc pas,
et la fermeture d'une fenêtre n'affecte pas les autres.

Utilisation (depuis n'importe quel dossier) :

    python lancer_interfaces.py              # ouvre toutes les interfaces
    python lancer_interfaces.py --liste      # affiche les interfaces disponibles
    python lancer_interfaces.py T1 T3        # n'ouvre que T1 et T3
    python lancer_interfaces.py T5           # n'ouvre que les interfaces de T5

Ctrl+C dans le terminal ferme toutes les fenêtres encore ouvertes.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent

# (identifiant, script relatif à la racine, description)
INTERFACES = [
    ("T1",        "T1/interface.py",                "Simulateur du réseau de base"),
    ("T2",        "T2/graphe_accessibilite.py",     "Graphe d'accessibilité du réseau de base"),
    ("T3",        "T3/interface_moniteur.py",       "Réseau supervisé par la place moniteur"),
    ("T4-calc",   "T4/Performances.py",             "Dates de tir et courbe lambda(k)"),
    ("T4",        "T4/interface_performance.py",    "Simulation interactive des performances"),
    ("T5",        "T5/interface.py",                "Simulateur de la variante Tool puis Mem"),
    ("T5-T2",     "T5/T2/graphe_accessibilite.py",  "Graphe d'accessibilité de la variante"),
    ("T5-T3",     "T5/T3/interface_moniteur.py",    "Réseau supervisé de la variante"),
]

DELAI_ENTRE_LANCEMENTS = 0.3   # secondes, pour que les fenêtres ne s'empilent pas d'un coup
DELAI_VERIFICATION = 3.0       # secondes, pour repérer une interface qui plante au démarrage


def selectionner(filtres: list[str]) -> list[tuple[str, str, str]]:
    """Garde les interfaces dont l'identifiant vaut ou commence par un filtre (T5 -> T5, T5-T2, T5-T3)."""
    if not filtres:
        return INTERFACES
    filtres = [f.upper() for f in filtres]
    choix = [i for i in INTERFACES
             if any(i[0].upper() == f or i[0].upper().startswith(f + "-") for f in filtres)]
    inconnus = [f for f in filtres
                if not any(i[0].upper() == f or i[0].upper().startswith(f + "-") for i in INTERFACES)]
    if inconnus:
        sys.exit(f"Identifiant(s) inconnu(s) : {', '.join(inconnus)}. "
                 f"Voir la liste avec : python {Path(__file__).name} --liste")
    return choix


def afficher_liste() -> None:
    print("Interfaces disponibles :")
    for ident, script, desc in INTERFACES:
        print(f"  {ident:<8} {script:<32} {desc}")


def verifier_dependances() -> None:
    manquants = []
    for module in ("tkinter", "numpy", "matplotlib"):
        try:
            __import__(module)
        except ImportError:
            manquants.append(module)
    if manquants:
        sys.exit("Module(s) manquant(s) : " + ", ".join(manquants) +
                 ".\nInstaller les dépendances avec : pip install -r requirements.txt"
                 "\n(Tkinter est fourni avec l'installateur officiel de Python.)")


def lancer(interfaces: list[tuple[str, str, str]]) -> int:
    processus: list[tuple[str, str, subprocess.Popen]] = []
    for ident, script, desc in interfaces:
        chemin = RACINE / script
        if not chemin.is_file():
            print(f"  [absent]  {ident:<8} {script}")
            continue
        p = subprocess.Popen([sys.executable, str(chemin)], cwd=RACINE)
        processus.append((ident, script, p))
        print(f"  [lancé]   {ident:<8} {desc}")
        time.sleep(DELAI_ENTRE_LANCEMENTS)

    if not processus:
        print("Aucune interface lancée.")
        return 1

    # Repère les interfaces qui s'arrêtent en erreur juste après le démarrage.
    time.sleep(DELAI_VERIFICATION)
    echecs = [(i, s, p.returncode) for i, s, p in processus
              if p.poll() is not None and p.returncode != 0]
    for ident, script, code in echecs:
        print(f"  [erreur]  {ident:<8} {script} s'est arrêté (code {code}), voir le message ci-dessus.")

    ouvertes = sum(1 for _, _, p in processus if p.poll() is None)
    print(f"\n{ouvertes} interface(s) ouverte(s). Fermez les fenêtres, ou Ctrl+C ici pour tout fermer.")

    try:
        for _, _, p in processus:
            p.wait()
    except KeyboardInterrupt:
        print("\nFermeture de toutes les interfaces...")
        for _, _, p in processus:
            if p.poll() is None:
                p.terminate()
        for _, _, p in processus:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()

    return 1 if echecs else 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ouvre toutes les interfaces graphiques du projet (T1 à T5).")
    parser.add_argument("interfaces", nargs="*",
                        help="identifiants à ouvrir (ex. T1 T3 T5) ; par défaut toutes")
    parser.add_argument("--liste", action="store_true",
                        help="affiche les interfaces disponibles sans rien lancer")
    args = parser.parse_args()

    if args.liste:
        afficher_liste()
        return

    choix = selectionner(args.interfaces)
    verifier_dependances()
    print(f"Lancement de {len(choix)} interface(s) depuis {RACINE}")
    sys.exit(lancer(choix))


if __name__ == "__main__":
    main()
