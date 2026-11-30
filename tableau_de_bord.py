"""Tableau de bord du projet : un bouton par interface graphique.

Chaque clic ouvre l'interface choisie dans son propre processus Python,
depuis la racine du projet. Le tableau de bord indique quelles interfaces
sont ouvertes et signale celles qui s'arrêtent sur une erreur.

Lancement, depuis la racine du projet :

    python tableau_de_bord.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

RACINE = Path(__file__).resolve().parent

# Sections du tableau de bord : (titre, [(titre de l'interface, description, script)])
SECTIONS = [
    ("Réseau de base : A1 prend Tool puis Mem, A2 prend Mem puis Tool", [
        ("Simulateur du workflow",
         "Tirer les transitions pas à pas ou en automatique (modèle T1)",
         "T1/interface.py"),
        ("Graphe d'accessibilité",
         "101 marquages, 202 arcs, 5 blocages mis en évidence (T2)",
         "T2/graphe_accessibilite.py"),
        ("Supervision par place moniteur",
         "Réseau corrigé : M(A1_Tool) + M(A2_Mem) ≤ 1, blocages supprimés (T3)",
         "T3/interface_moniteur.py"),
    ]),
    ("Performance : graphe d'événements temporisé", [
        ("Simulation des performances",
         "Animation des tâches, temps de cycle et débit selon k (T4)",
         "T4/interface_performance.py"),
        ("Courbes de cadence λ(k)",
         "Dates de tir pour k = 2 et saturation du débit (T4)",
         "T4/Performances.py"),
    ]),
    ("Variante : A1 et A2 prennent Tool puis Mem", [
        ("Simulateur de la variante",
         "Même workflow avec un ordre d'acquisition commun (T5)",
         "T5/interface.py"),
        ("Graphe d'accessibilité de la variante",
         "94 marquages, 184 arcs, aucun blocage (T5 / T2)",
         "T5/T2/graphe_accessibilite.py"),
        ("Supervision de la variante",
         "Le moniteur devient redondant, permissivité 100 % (T5 / T3)",
         "T5/T3/interface_moniteur.py"),
    ]),
]

COULEURS = {
    "fond": "#f4f6f9",
    "carte": "#ffffff",
    "bordure": "#d8dde6",
    "titre": "#1f2a44",
    "texte": "#5a6478",
    "accent": "#2f6fdf",
    "ouvert": "#1e8e3e",
    "ferme": "#8a93a5",
    "erreur": "#c5221f",
}
INTERVALLE_SUIVI_MS = 500


class Interface:
    """Une interface du projet et le processus qui l'affiche."""

    def __init__(self, titre: str, description: str, script: str):
        self.titre = titre
        self.description = description
        self.script = script
        self.processus: subprocess.Popen | None = None
        self.arretee_par_tableau = False
        self.journal_erreurs = None
        self.etat: tk.Label | None = None
        self.bouton: ttk.Button | None = None

    @property
    def ouverte(self) -> bool:
        return self.processus is not None and self.processus.poll() is None

    def ouvrir(self) -> None:
        if self.ouverte:
            return
        chemin = RACINE / self.script
        if not chemin.is_file():
            messagebox.showerror("Fichier introuvable", f"{self.script} est absent du projet.")
            return
        self.arretee_par_tableau = False
        self.journal_erreurs = tempfile.TemporaryFile(mode="w+")
        self.processus = subprocess.Popen(
            [sys.executable, str(chemin)], cwd=RACINE, stderr=self.journal_erreurs)

    def fermer(self) -> None:
        if self.ouverte:
            self.arretee_par_tableau = True
            self.processus.terminate()

    def derniere_erreur(self) -> str:
        if self.journal_erreurs is None:
            return ""
        self.journal_erreurs.seek(0)
        lignes = self.journal_erreurs.read().strip().splitlines()
        return "\n".join(lignes[-12:])


class TableauDeBord:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.interfaces: list[Interface] = []
        self.erreurs_signalees: set[int] = set()

        root.title("Réseaux de Petri : tableau de bord")
        root.configure(bg=COULEURS["fond"])
        root.minsize(620, 400)
        self._styles()
        self._construire()
        root.protocol("WM_DELETE_WINDOW", self.quitter)
        self.suivre()

    def _styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Ouvrir.TButton", font=("Segoe UI", 10, "bold"),
                        foreground="#ffffff", background=COULEURS["accent"],
                        borderwidth=0, padding=(14, 6))
        style.map("Ouvrir.TButton",
                  background=[("disabled", "#b7c6e6"), ("active", "#2559b8")])
        style.configure("Action.TButton", font=("Segoe UI", 10), padding=(12, 6))

    def _construire(self) -> None:
        c = COULEURS
        entete = tk.Frame(self.root, bg=c["fond"])
        entete.pack(fill="x", padx=20, pady=(18, 6))
        tk.Label(entete, text="Workflow d'agents LLM et réseaux de Petri",
                 font=("Segoe UI", 16, "bold"), fg=c["titre"], bg=c["fond"]).pack(anchor="w")
        tk.Label(entete, text="Cliquez sur « Ouvrir » pour lancer une interface. "
                              "Plusieurs interfaces peuvent rester ouvertes en même temps.",
                 font=("Segoe UI", 10), fg=c["texte"], bg=c["fond"]).pack(anchor="w", pady=(2, 0))

        actions = tk.Frame(entete, bg=c["fond"])
        actions.pack(anchor="w", pady=(10, 0))
        ttk.Button(actions, text="Tout ouvrir", style="Action.TButton",
                   command=self.tout_ouvrir).pack(side="left")
        ttk.Button(actions, text="Tout fermer", style="Action.TButton",
                   command=self.tout_fermer).pack(side="left", padx=(8, 0))

        # Zone défilante pour les petits écrans.
        conteneur = tk.Frame(self.root, bg=c["fond"])
        conteneur.pack(fill="both", expand=True, padx=(20, 8), pady=(6, 16))
        canevas = tk.Canvas(conteneur, bg=c["fond"], highlightthickness=0)
        defilement = ttk.Scrollbar(conteneur, orient="vertical", command=canevas.yview)
        contenu = tk.Frame(canevas, bg=c["fond"])
        contenu.bind("<Configure>", lambda e: canevas.configure(scrollregion=canevas.bbox("all")))
        fenetre = canevas.create_window((0, 0), window=contenu, anchor="nw")
        canevas.bind("<Configure>", lambda e: canevas.itemconfigure(fenetre, width=e.width))
        canevas.configure(yscrollcommand=defilement.set)
        canevas.pack(side="left", fill="both", expand=True)
        defilement.pack(side="right", fill="y")
        self.root.bind_all("<MouseWheel>",
                           lambda e: canevas.yview_scroll(int(-e.delta / 120), "units"))

        for titre_section, elements in SECTIONS:
            tk.Label(contenu, text=titre_section, font=("Segoe UI", 11, "bold"),
                     fg=c["accent"], bg=c["fond"]).pack(anchor="w", pady=(12, 4))
            for titre, description, script in elements:
                interface = Interface(titre, description, script)
                self.interfaces.append(interface)
                self._carte(contenu, interface)

    def _carte(self, parent: tk.Frame, interface: Interface) -> None:
        c = COULEURS
        carte = tk.Frame(parent, bg=c["carte"], highlightbackground=c["bordure"],
                         highlightthickness=1)
        carte.pack(fill="x", pady=3, padx=(0, 8))
        textes = tk.Frame(carte, bg=c["carte"])
        textes.pack(side="left", fill="x", expand=True, padx=14, pady=10)
        tk.Label(textes, text=interface.titre, font=("Segoe UI", 11, "bold"),
                 fg=c["titre"], bg=c["carte"]).pack(anchor="w")
        tk.Label(textes, text=interface.description, font=("Segoe UI", 9),
                 fg=c["texte"], bg=c["carte"], justify="left",
                 wraplength=420).pack(anchor="w")

        droite = tk.Frame(carte, bg=c["carte"])
        droite.pack(side="right", padx=14)
        interface.bouton = ttk.Button(droite, text="Ouvrir", style="Ouvrir.TButton",
                                      command=lambda i=interface: self.ouvrir(i))
        interface.bouton.pack(side="right")
        interface.etat = tk.Label(droite, text="● Fermée", font=("Segoe UI", 9),
                                  fg=c["ferme"], bg=c["carte"], width=10, anchor="e")
        interface.etat.pack(side="right", padx=(0, 10))

    def ouvrir(self, interface: Interface) -> None:
        self.erreurs_signalees.discard(id(interface))
        interface.ouvrir()
        self.rafraichir(interface)

    def tout_ouvrir(self) -> None:
        for interface in self.interfaces:
            self.ouvrir(interface)

    def tout_fermer(self) -> None:
        for interface in self.interfaces:
            interface.fermer()

    def rafraichir(self, interface: Interface) -> None:
        c = COULEURS
        p = interface.processus
        if interface.ouverte:
            interface.etat.config(text="● Ouverte", fg=c["ouvert"])
            interface.bouton.state(["disabled"])
            return
        interface.bouton.state(["!disabled"])
        if p is not None and p.returncode != 0 and not interface.arretee_par_tableau:
            interface.etat.config(text="● Erreur", fg=c["erreur"])
            if id(interface) not in self.erreurs_signalees:
                self.erreurs_signalees.add(id(interface))
                messagebox.showerror(
                    "Erreur au lancement",
                    f"« {interface.titre} » s'est arrêtée (code {p.returncode}).\n\n"
                    f"{interface.derniere_erreur() or 'Aucun message.'}")
        else:
            interface.etat.config(text="● Fermée", fg=c["ferme"])

    def suivre(self) -> None:
        for interface in self.interfaces:
            self.rafraichir(interface)
        self.root.after(INTERVALLE_SUIVI_MS, self.suivre)

    def quitter(self) -> None:
        ouvertes = [i for i in self.interfaces if i.ouverte]
        if ouvertes and messagebox.askyesno(
                "Quitter", f"Fermer aussi les {len(ouvertes)} interface(s) encore ouverte(s) ?"):
            self.tout_fermer()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    TableauDeBord(root)
    root.mainloop()


if __name__ == "__main__":
    main()
