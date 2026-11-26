
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import random

from pathlib import Path
import sys
from types import SimpleNamespace

T5_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T5_DIR))                    # T5/model.py (variante)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import model as initial
import moniteur as sup

# Reconstruire les dictionnaires Pre/Post AVEC la place pc a partir
# des valeurs calculees par moniteur.py.
pre_sup = {t: dict(initial.pre[t]) for t in initial.T}
post_sup = {t: dict(initial.post[t]) for t in initial.T}
for j, t in enumerate(initial.T):
    if int(sup.pre_pc[j]) > 0:
        pre_sup[t]["pc"] = int(sup.pre_pc[j])
    if int(sup.post_pc[j]) > 0:
        post_sup[t]["pc"] = int(sup.post_pc[j])


def enabled(M, t):
    if t not in sup.T_sup:
        raise ValueError(f"Transition inconnue : {t}")
    return (all(M[p] >= w for p, w in pre_sup[t].items())
            and all(M[p] < w for p, w in initial.inhib.get(t, {}).items()))


def fire(M, t):
    if not enabled(M, t):
        raise ValueError(f"Transition non sensibilisee : {t}")
    N = dict(M)
    for p, w in pre_sup[t].items():
        N[p] -= w
    for p, w in post_sup[t].items():
        N[p] += w
    assert N["A1_Tool"] + N["A2_Tool"] + N["pc"] == sup.b
    return N


m = SimpleNamespace(
    P=sup.P_sup, T=sup.T_sup, pre=pre_sup, post=post_sup,
    inhib=initial.inhib, M0=sup.M0_sup_dict,
    K=initial.K, R=initial.R, enabled=enabled, fire=fire,
)



# POSITIONS DES NOEUDS


POS = {
    "Q": (80, 330),
    "Tool": (300, 330),
    "Mem": (560, 330),

    "A1_idle": (430, 75),
    "A1_Tool": (340, 150),
    "A1_TM": (520, 150),

    "A2_idle": (430, 585),
    "A2_Tool": (340, 510),
    "A2_TM": (520, 510),

    "Res": (740, 330),
    "Bud": (860, 330),
    "Done": (990, 250),
    "Fail": (990, 410),
    "pc": (150, 330),

    "a1_tool": (250, 150),
    "a1_mem": (430, 150),
    "a1_fin": (610, 150),

    "a2_tool": (250, 510),
    "a2_mem": (430, 510),
    "a2_fin": (610, 510),

    "v_retry": (740, 200),
    "v_accept": (860, 250),
    "v_abandon": (860, 410),
}

# Arc de retour : reprise vers Q
VIA = {
    ("v_retry", "Q"): [(740, 25), (80, 25)]
}

# Couleurs des agents
COL = {
    "a1": "#2563eb",
    "a2": "#ea580c"
}

# Decalage des noms des places
LDY = {
    "A1_idle": -34,
    "Bud": -34,
    "pc": -34
}

# Decalage des noms des transitions
TDY = {
    "v_abandon": 32
}

# Etiquettes des transitions
LABEL = {
    "a1_tool": "A1 prend Tool",
    "a1_mem": "A1 prend Mem",
    "a1_fin": "A1 fin",

    "a2_mem": "A2 prend Mem",
    "a2_tool": "A2 prend Tool",
    "a2_fin": "A2 fin",

    "v_retry": "reprise (Bud)",
    "v_accept": "v_accept",
    "v_abandon": "abandon (Bud=0)"
}


# INTERFACE GRAPHIQUE


class App:

    def __init__(s, root):

        s.root = root
        s.auto = False

        # Identifiants des animations programmees
        s.auto_id = None
        s.replay_id = None

        root.title(
            "T5/T3 - Reseau de Petri supervise (moniteur pc)"
        )

        # BARRE SUPERIEURE
  

        bar = ttk.Frame(root)
        bar.pack(fill="x", padx=6, pady=4)

        s.k = tk.IntVar(value=m.K)
        s.r = tk.IntVar(value=m.R)

        # k : nombre de taches
        ttk.Label(
            bar, text="k ="
        ).pack(side="left")

        ttk.Spinbox(
            bar,
            from_=1,
            to=5,
            width=3,
            textvariable=s.k,
            command=s.reset
        ).pack(side="left", padx=(0, 8))

        # r : budget de reprises
        ttk.Label(
            bar, text="r ="
        ).pack(side="left")

        ttk.Spinbox(
            bar,
            from_=0,
            to=5,
            width=3,
            textvariable=s.r,
            command=s.reset
        ).pack(side="left", padx=(0, 8))

        # Boutons
        boutons = [
            ("Reset", s.reset),
            ("Annuler", s.undo),
            ("Pas aleatoire", s.rand_step),
            ("Auto", s.toggle_auto),
            ("Analyse", s.analyse),
            ("Tester blocage evite", s.demo_blocage)
        ]

        for texte, commande in boutons:

            ttk.Button(
                bar,
                text=texte,
                command=commande
            ).pack(side="left", padx=2)

        # Statut du reseau
        s.status = tk.Label(
            bar,
            text="",
            font=("Segoe UI", 11, "bold"),
            padx=10
        )

        s.status.pack(side="left")

   
        # ZONE PRINCIPALE
       

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)

        # Canvas : reseau graphique
        s.cv = tk.Canvas(
            body,
            width=1060,
            height=630,
            bg="white"
        )

        s.cv.pack(side="left")

        # Journal
        s.txt = tk.Text(
            body,
            width=42,
            font=("Consolas", 10)
        )

        s.txt.pack(side="left", fill="y")

        # Historique et chemin minimal
        s.hist = []
        s.path = None

        # Verification de coherence avec model.py
        if set(POS) != set(m.P) | set(m.T):
            raise ValueError(
                "Les noeuds de POS ne correspondent "
                "pas au modele."
            )

        s.reset()

    # GESTION DE L'ETAT


    def M0(s):
        """
        Marquage initial correspondant aux parametres
        choisis dans l'interface.
        """

        M = dict(m.M0)

        M["Q"] = s.k.get()
        M["Bud"] = s.r.get()

        return M

    def stop_animations(s):
        """Arrete les animations programmees."""

        s.auto = False

        if s.auto_id is not None:
            s.root.after_cancel(s.auto_id)
            s.auto_id = None

        if s.replay_id is not None:
            s.root.after_cancel(s.replay_id)
            s.replay_id = None

    def reset(s):
        """Retour au marquage initial."""

        s.stop_animations()

        try:
            k = s.k.get()
            r = s.r.get()

            if k < 1 or r < 0:
                raise ValueError(
                    "Il faut k >= 1 et r >= 0."
                )

        except (tk.TclError, ValueError):
            messagebox.showerror(
                "Parametres invalides",
                "Verifier les valeurs de k et r."
            )
            return

        s.M = s.M0()
        s.hist = []
        s.path = None

        s.txt.delete("1.0", "end")
        s.txt.insert("end", "Journal des tirs\n")

        s.draw()

    def actualiser_journal(s):
        """Reconstruit le journal depuis l'historique."""

        s.txt.delete("1.0", "end")
        s.txt.insert("end", "Journal des tirs\n")

        for i, (_, t) in enumerate(s.hist, start=1):
            s.txt.insert(
                "end",
                f"{i:2d}. {t}\n"
            )

        s.txt.see("end")

    def fire(s, t, manual=True):
        """Tire une transition sensibilisee."""

        if manual:
            s.stop_animations()

        if not m.enabled(s.M, t):
            return

        # Sauvegarder l'etat precedent
        s.hist.append((dict(s.M), t))

        # Effectuer le tir
        s.M = m.fire(s.M, t)

        # Actualiser l'affichage
        s.actualiser_journal()
        s.draw()

    def undo(s):
        """Annule le dernier tir."""

        s.stop_animations()

        if s.hist:

            ancien_M, _ = s.hist.pop()

            s.M = ancien_M

            s.actualiser_journal()
            s.draw()

    def en(s):
        """Transitions sensibilisees."""

        return [
            t for t in m.T
            if m.enabled(s.M, t)
        ]

    def ok_final(s, M):
      
        """Verifie une terminaison correcte :
        - toutes les taches sont traitees ;
        - aucune tache en attente ou en verification ;
        - les agents sont disponibles ;
        - les ressources sont restituees. """
     

        return (
            M["pc"] == 1
            and M["Done"] + M["Fail"] == s.k.get()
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

  
    # EXECUTION ALEATOIRE ET AUTOMATIQUE
  

    def rand_step(s, manual=True):
        """Tire une transition choisie aleatoirement."""

        e = s.en()

        if e:
            s.fire(random.choice(e), manual=manual)

        else:
            s.auto = False

    def toggle_auto(s):
        """Active ou desactive l'execution automatique."""

        if s.auto:
            s.stop_animations()

        else:
            s.stop_animations()
            s.auto = True
            s.loop()

    def loop(s):
        """Execution automatique avec temporisation."""

        s.auto_id = None

        if not s.auto:
            return

        if s.en():

            s.rand_step(manual=False)

            s.auto_id = s.root.after(
                450,
                s.loop
            )

        else:
            s.auto = False

 
    #  DESSIN DES ARCS
   

    def edge(s, a, b, color, inhib=False):

        pts = (
            [POS[a]]
            + VIA.get((a, b), [])
            + [POS[b]]
        )

        def cut(p, q, d):
            """Decale l'extremite d'un arc."""

            dx = q[0] - p[0]
            dy = q[1] - p[1]

            n = max(
                (dx * dx + dy * dy) ** 0.5,
                1
            )

            return (
                p[0] + dx / n * d,
                p[1] + dy / n * d
            )

        pts[0] = cut(
            pts[0],
            pts[1],
            24
        )

        pts[-1] = cut(
            pts[-1],
            pts[-2],
            22 if inhib else 24
        )

        flat = [
            coord
            for point in pts
            for coord in point
        ]

        if inhib:

            # Arc inhibiteur : termine par un cercle
            s.cv.create_line(
                *flat,
                fill=color,
                width=2
            )

            x, y = pts[-1]

            s.cv.create_oval(
                x - 5, y - 5,
                x + 5, y + 5,
                outline=color,
                fill="white",
                width=2
            )

        else:

            # Arc ordinaire
            s.cv.create_line(
                *flat,
                fill=color,
                width=2,
                arrow=tk.LAST,
                arrowshape=(10, 12, 4)
            )

    # ========================================================
    # 6. DESSIN DU RESEAU
    # ========================================================

    def draw(s):

        c = s.cv
        c.delete("all")

        # ----------------------------------------------------
        # ARCS
        # ----------------------------------------------------

        for t in m.T:

            col = COL.get(t[:2], "#555")

            # Arcs Pre
            for p in m.pre[t]:
                s.edge(p, t, "#0284c7" if p == "pc" else col)

            # Arcs Post
            for p in m.post[t]:
                couleur = (
                    "#0284c7" if p == "pc"
                    else "#dc2626" if t == "v_retry" and p == "Q"
                    else col
                )
                s.edge(t, p, couleur)

            # Arcs inhibiteurs
            for p in m.inhib.get(t, {}):

                s.edge(
                    p,
                    t,
                    "#dc2626",
                    inhib=True
                )

     
        # PLACES
     
        for p in m.P:

            x, y = POS[p]
            n = s.M[p]

            out = (
                "#0284c7" if p == "pc"
                else "#7c3aed" if p in ("Tool", "Mem", "Bud")
                else "#222"
            )

            c.create_oval(
                x - 22, y - 22,
                x + 22, y + 22,
                fill="#dbeafe" if p == "pc" else "#fef9c3" if n else "white",
                outline=out,
                width=2
            )

            # Nombre de jetons
            c.create_text(
                x,
                y,
                text=str(n) if n else "",
                font=("Segoe UI", 13, "bold")
            )

            # Nom de la place
            c.create_text(
                x,
                y + LDY.get(p, 34),
                text=p,
                font=("Segoe UI", 9)
            )

     
        # TRANSITIONS
   

        en = s.en()

        for t in m.T:

            x, y = POS[t]

            pre_ok = all(
                s.M[p] >= w
                for p, w in m.pre[t].items()
            )

            # Vert : sensibilisee
            # Rouge : inhibee
            # Noir : non sensibilisee

            fill = (
                "#16a34a" if t in en
                else "#dc2626" if pre_ok
                else "#111"
            )

            tag = "t_" + t

            c.create_rectangle(
                x - 7,
                y - 20,
                x + 7,
                y + 20,
                fill=fill,
                outline=fill,
                tags=tag
            )

            c.create_text(
                x,
                y + TDY.get(t, -32),
                text=LABEL[t],
                font=("Segoe UI", 9, "italic"),
                tags=tag
            )

            # Clic sur une transition sensibilisee
            if t in en:

                c.tag_bind(
                    tag,
                    "<Button-1>",
                    lambda e, t=t: s.fire(t)
                )
# ----------------------------------------------------
        # STATUT DU RESEAU
       

        assert s.M["A1_Tool"] + s.M["A2_Tool"] + s.M["pc"] == 1
        c.create_text(182, 382, text="Moniteur : pc + A1_Tool + A2_Tool = 1",
                      fill="#0369a1", font=("Segoe UI", 9, "bold"))

        if en:

            s.status.config(
                text=f"{len(en)} transition(s) tirable(s)",
                fg="#16a34a"
            )

        elif s.ok_final(s.M):

            s.status.config(
                text="TERMINAISON CORRECTE",
                fg="#16a34a"
            )

        else:

            s.status.config(
                text="BLOCAGE (interblocage)",
                fg="#dc2626"
            )

   
    # 7. ANALYSE : GRAPHE D'ACCESSIBILITE
  

    def analyse(s):
        """Exploration BFS des marquages accessibles."""

        s.stop_animations()

        def key(M):
            return tuple(M[p] for p in m.P)

        M0 = s.M0()

        seen = {
            key(M0): (M0, None, None)
        }

        dq = deque([M0])

        has = set()

        limite = 200000

        while dq:

            M = dq.popleft()

            for t in m.T:

                if m.enabled(M, t):

                    N = m.fire(M, t)

                    has.add(key(M))

                    if key(N) not in seen:

                        if len(seen) >= limite:
                            messagebox.showwarning(
                                "Analyse interrompue",
                                "Limite de marquages atteinte."
                            )
                            return

                        seen[key(N)] = (
                            N,
                            key(M),
                            t
                        )

                        dq.append(N)

      
        # MARQUAGES SANS SUCCESSEUR
  

        dead = [
            k for k in seen
            if k not in has
        ]

        good = [
            k for k in dead
            if s.ok_final(seen[k][0])
        ]

        bad = [
            k for k in dead
            if k not in good
        ]

        # ----------------------------------------------------
        # CHEMIN MINIMAL VERS UN BLOCAGE
        # ----------------------------------------------------

        s.path = None

        if bad:

            k = bad[0]
            seq = []

            while seen[k][1] is not None:

                seq.append(seen[k][2])
                k = seen[k][1]

            # BFS : chemin de longueur minimale
            s.path = seq[::-1]

        
        # AFFICHAGE DES RESULTATS
    

        s.txt.insert(
            "end",
            f"\n--- Analyse "
            f"(k={s.k.get()}, r={s.r.get()}) ---\n"

            f"marquages atteignables : {len(seen)}\n"
            f"sans successeur : {len(dead)}\n"
            f"  terminaisons correctes : {len(good)}\n"
            f"  blocages : {len(bad)}\n"
        )

        if s.path:

            s.txt.insert(
                "end",
                f"sequence minimale vers blocage "
                f"({len(s.path)} tirs) :\n  "
                + " ".join(s.path)
                + "\n"
            )

        s.txt.see("end")

   
    # 8. DEMONTRER QUE LE MONITEUR EMPECHE L'INTERBLOCAGE


    def demo_blocage(s):
        """A1 prend Tool ; A2 essaie Tool : refuse (Tool pris, pc = 0)."""
        s.reset()
        s.fire("a1_tool")
        assert s.M["pc"] == 0 and s.M["A1_Tool"] == 1
        assert not m.enabled(s.M, "a2_tool")
        s.txt.insert("end", "\n--- Demonstration du controle (variante T5) ---\n")
        s.txt.insert("end", "a1_tool a ete tire : Tool = 0 et pc = 0.\n")
        s.txt.insert("end", "a2_tool est desactivee (par Tool ET par pc) : le moniteur\n")
        s.txt.insert("end", "est redondant, il n'ajoute aucune restriction.\n")
        s.txt.insert("end", "Pas d'interblocage : A2 attend Tool, A1 poursuit avec Mem.\n")
        s.txt.see("end")
        messagebox.showinfo(
            "Pas d'interblocage",
            "Apres a1_tool, a2_tool est desactivee (Tool pris, pc = 0).\n"
            "A1 prend Mem puis restitue Tool, Mem et pc : A2 repart.\n"
            "Le moniteur est redondant : meme ordre Tool puis Mem."
        )



# LANCEMENT DE L'INTERFACE


if __name__ == "__main__":

    root = tk.Tk()

    App(root)

    root.mainloop()
