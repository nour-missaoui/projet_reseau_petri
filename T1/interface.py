
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import random

import model as m



# POSITIONS DES NOEUDS


POS = {
    "Q": (80, 330),
    "Tool": (300, 330),
    "Mem": (560, 330),

    "A1_idle": (430, 75),
    "A1_Tool": (340, 150),
    "A1_TM": (520, 150),

    "A2_idle": (430, 585),
    "A2_Mem": (340, 510),
    "A2_MT": (520, 510),

    "Res": (740, 330),
    "Bud": (860, 330),
    "Done": (990, 250),
    "Fail": (990, 410),

    "a1_tool": (250, 150),
    "a1_mem": (430, 150),
    "a1_fin": (610, 150),

    "a2_mem": (250, 510),
    "a2_tool": (430, 510),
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
    "Bud": -34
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
            "Workflow d'agents LLM - reseau de Petri"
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
            ("Rejouer vers un blocage", s.replay)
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

    # 3. GESTION DE L'ETAT
    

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
        #Arrete les animations programmees.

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
        """
        Verifie une terminaison correcte :
        - toutes les taches sont traitees ;
        - aucune tache en attente ou en verification ;
        - les agents sont disponibles ;
        - les ressources sont restituees.
        """

        return (
            M["Done"] + M["Fail"] == s.k.get()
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

    
    # 4. EXECUTION ALEATOIRE ET AUTOMATIQUE
 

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


    # DESSIN DU RESEAU
  

    def draw(s):

        c = s.cv
        c.delete("all")

    
        # ARCS
       

        for t in m.T:

            col = COL.get(t[:2], "#555")

            # Arcs Pre
            for p in m.pre[t]:
                s.edge(p, t, col)

            # Arcs Post
            for p in m.post[t]:

                couleur = (
                    "#dc2626"
                    if t == "v_retry" and p == "Q"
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
                "#7c3aed"
                if p in ("Tool", "Mem", "Bud")
                else "#222"
            )

            c.create_oval(
                x - 22, y - 22,
                x + 22, y + 22,
                fill="#fef9c3" if n else "white",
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

       
        # STATUT DU RESEAU
       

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

    # ANALYSE : GRAPHE D'ACCESSIBILITE
   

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

      
        # CHEMIN MINIMAL VERS UN BLOCAGE
       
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

   
    # REJOUER UNE SEQUENCE VERS UN BLOCAGE
    

    def replay(s):

        s.stop_animations()

        if s.path is None:
            s.analyse()

        if not s.path:
            return

        seq = list(s.path)

        # Reinitialiser le marquage
        s.reset()

        # Conserver la sequence
        s.path = seq

        def step(i=0):

            s.replay_id = None

            if i < len(seq):

                t = seq[i]

                if not m.enabled(s.M, t):
                    return

                s.fire(t, manual=False)

                if i + 1 < len(seq):
                    s.replay_id = s.root.after(
                        700,
                        step,
                        i + 1
                    )

        step()



# LANCEMENT DE L'INTERFACE


if __name__ == "__main__":

    root = tk.Tk()

    App(root)

    root.mainloop()
