import random
import sys
import tkinter as tk
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tkinter import messagebox, ttk

ROOT = Path(__file__).resolve().parent
for _sub in ("T3", "T2", ""):
    sys.path.insert(0, str(ROOT / _sub))

import model as m
import moniteur as supervision
import verification as verification_t3
from accessibilite import chemin, explorer, terminaison_correcte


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

VIA = {("v_retry", "Q"): [(740, 25), (80, 25)]}
AGENT_COLORS = {"a1": "#2563eb", "a2": "#ea580c"}
PLACE_LABEL_Y = {"A1_idle": -34, "Bud": -34}
TRANSITION_LABEL_Y = {"v_abandon": 32}
TRANSITION_LABELS = {
    "a1_tool": "A1 prend Tool",
    "a1_mem": "A1 prend Mem",
    "a1_fin": "A1 fin",
    "a2_tool": "A2 prend Tool",
    "a2_mem": "A2 prend Mem",
    "a2_fin": "A2 fin",
    "v_retry": "reprise (Bud)",
    "v_accept": "accepter",
    "v_abandon": "abandon (Bud=0)",
}


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("T5 — Autre ordre d'acquisition (Tool puis Mem) | Réseau de Petri")
        self.root.geometry("1430x740")
        self.root.minsize(1200, 700)
        self.auto = False
        self.auto_id = None
        self.history = []

        toolbar = ttk.Frame(root, padding=(8, 8))
        toolbar.pack(fill="x")

        self.k = tk.IntVar(value=m.K)
        self.r = tk.IntVar(value=m.R)
        ttk.Label(toolbar, text="k =").pack(side="left")
        k_spin = ttk.Spinbox(
            toolbar, from_=1, to=5, width=3, textvariable=self.k
        )
        k_spin.pack(side="left", padx=(2, 8))
        ttk.Label(toolbar, text="r =").pack(side="left")
        r_spin = ttk.Spinbox(
            toolbar, from_=0, to=5, width=3, textvariable=self.r
        )
        r_spin.pack(side="left", padx=(2, 8))
        k_spin.bind("<Return>", lambda _event: self.reset())
        r_spin.bind("<Return>", lambda _event: self.reset())
        k_spin.bind("<FocusOut>", lambda _event: self.reset())
        r_spin.bind("<FocusOut>", lambda _event: self.reset())

        for label, command in (
            ("Réinitialiser", self.reset),
            ("Annuler", self.undo),
            ("Pas aléatoire", self.random_step),
            ("Auto", self.toggle_auto),
            ("Diagnostic T2", self.analyse_t2),
            ("Supervision T3", self.analyse_t3),
        ):
            ttk.Button(toolbar, text=label, command=command).pack(
                side="left", padx=3
            )

        self.status = tk.StringVar()
        ttk.Label(
            toolbar, textvariable=self.status, font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=10)

        body = ttk.Frame(root, padding=(8, 0, 8, 8))
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(
            body,
            width=1060,
            height=630,
            bg="white",
            highlightthickness=1,
            highlightbackground="#d1d5db",
        )
        self.canvas.pack(side="left", fill="both", expand=False)

        side = ttk.Frame(body, padding=(10, 4), width=330)
        side.pack(side="left", fill="both", expand=True)
        side.pack_propagate(False)
        ttk.Label(
            side, text="T5 — AUTRE ORDRE D'ACQUISITION", font=("Segoe UI", 12, "bold")
        ).pack(anchor="w")
        ttk.Label(
            side,
            text="A1 et A2 prennent Tool puis Mem.\n"
            "La place Tool, de capacité 1, impose un ordre d'accès "
            "commun aux deux agents.",
            wraplength=300,
            justify="left",
        ).pack(anchor="w", pady=(5, 10))
        ttk.Separator(side).pack(fill="x", pady=5)
        ttk.Label(side, text="ÉTAT DU RÉSEAU", font=("Segoe UI", 10, "bold")).pack(
            anchor="w"
        )
        self.state_text = tk.StringVar()
        ttk.Label(
            side,
            textvariable=self.state_text,
            font=("Consolas", 10),
            justify="left",
        ).pack(anchor="w", pady=(5, 8))
        ttk.Separator(side).pack(fill="x", pady=5)
        ttk.Label(side, text="JOURNAL / ANALYSES", font=("Segoe UI", 10, "bold")).pack(
            anchor="w"
        )
        self.log = tk.Text(
            side,
            width=42,
            font=("Consolas", 9),
            wrap="word",
            bg="#f8fafc",
            relief="flat",
        )
        self.log.pack(fill="both", expand=True, pady=(5, 0))

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        if set(POS) != set(m.P) | set(m.T):
            raise ValueError("Les positions de l'interface ne correspondent pas au modele T5.")
        self.reset()

    def initial_marking(self):
        marking = dict(m.M0)
        marking["Q"] = self.k.get()
        marking["Bud"] = self.r.get()
        return marking

    def stop_auto(self):
        self.auto = False
        if self.auto_id is not None:
            self.root.after_cancel(self.auto_id)
            self.auto_id = None

    def close(self):
        self.stop_auto()
        self.root.destroy()

    def reset(self):
        self.stop_auto()
        try:
            k, retries = self.k.get(), self.r.get()
            if not 1 <= k <= 5 or not 0 <= retries <= 5:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showerror(
                "Paramètres invalides", "Choisissez k entre 1 et 5 et r entre 0 et 5."
            )
            return

        self.marking = self.initial_marking()
        self.history = []
        self.log.delete("1.0", "end")
        self.log.insert("end", "T5 — A1 et A2 acquièrent Tool puis Mem.\n")
        self.draw()

    def enabled_transitions(self):
        return [t for t in m.T if m.enabled(self.marking, t)]

    def fire(self, transition, manual=True):
        if manual:
            self.stop_auto()
        if not m.enabled(self.marking, transition):
            return
        self.history.append((dict(self.marking), transition))
        self.marking = m.fire(self.marking, transition)
        self.log.insert("end", f"{len(self.history):3d}. {transition}\n")
        self.log.see("end")
        self.draw()

    def undo(self):
        self.stop_auto()
        if self.history:
            self.marking, _ = self.history.pop()
            self.log.delete("1.0", "end")
            self.log.insert("end", "T5 — A1 et A2 acquièrent Tool puis Mem.\n")
            for index, (_, transition) in enumerate(self.history, start=1):
                self.log.insert("end", f"{index:3d}. {transition}\n")
            self.draw()

    def random_step(self, manual=True):
        enabled = self.enabled_transitions()
        if enabled:
            self.fire(random.choice(enabled), manual=manual)

    def toggle_auto(self):
        if self.auto:
            self.stop_auto()
            self.draw()
            return
        self.auto = True
        self.auto_loop()

    def auto_loop(self):
        self.auto_id = None
        if not self.auto:
            return
        if self.enabled_transitions():
            self.random_step(manual=False)
            self.auto_id = self.root.after(500, self.auto_loop)
        else:
            self.stop_auto()

    def draw_edge(self, start, end, color, inhibitor=False):
        points = [POS[start], *VIA.get((start, end), []), POS[end]]

        def shorten(point, next_point, distance):
            dx = next_point[0] - point[0]
            dy = next_point[1] - point[1]
            norm = max((dx * dx + dy * dy) ** 0.5, 1)
            return point[0] + dx / norm * distance, point[1] + dy / norm * distance

        points[0] = shorten(points[0], points[1], 24)
        points[-1] = shorten(points[-1], points[-2], 22 if inhibitor else 24)
        coords = [value for point in points for value in point]
        if inhibitor:
            self.canvas.create_line(*coords, fill=color, width=2)
            x, y = points[-1]
            self.canvas.create_oval(
                x - 5, y - 5, x + 5, y + 5, fill="white", outline=color, width=2
            )
        else:
            self.canvas.create_line(
                *coords, fill=color, width=2, arrow=tk.LAST, arrowshape=(10, 12, 4)
            )

    def draw(self):
        canvas = self.canvas
        canvas.delete("all")
        for transition in m.T:
            color = AGENT_COLORS.get(transition[:2], "#475569")
            for place in m.pre[transition]:
                self.draw_edge(place, transition, color)
            for place in m.post[transition]:
                edge_color = (
                    "#dc2626"
                    if transition == "v_retry" and place == "Q"
                    else color
                )
                self.draw_edge(transition, place, edge_color)
            for place in m.inhib.get(transition, {}):
                self.draw_edge(place, transition, "#dc2626", inhibitor=True)

        for place in m.P:
            x, y = POS[place]
            tokens = self.marking[place]
            resource = place in {"Tool", "Mem", "Bud"}
            outline = "#7c3aed" if resource else "#222222"
            canvas.create_oval(
                x - 22,
                y - 22,
                x + 22,
                y + 22,
                fill="#fef9c3" if tokens else "white",
                outline=outline,
                width=2,
            )
            canvas.create_text(
                x, y, text=str(tokens) if tokens else "", font=("Segoe UI", 13, "bold")
            )
            canvas.create_text(
                x,
                y + PLACE_LABEL_Y.get(place, 34),
                text=place,
                font=("Segoe UI", 9),
            )

        enabled = self.enabled_transitions()
        for transition in m.T:
            x, y = POS[transition]
            ordinary_inputs_enabled = all(
                self.marking[place] >= weight
                for place, weight in m.pre[transition].items()
            )
            fill = (
                "#16a34a"
                if transition in enabled
                else "#dc2626"
                if ordinary_inputs_enabled
                else "#111827"
            )
            tag = f"transition_{transition}"
            canvas.create_rectangle(
                x - 7, y - 20, x + 7, y + 20, fill=fill, outline=fill, tags=tag
            )
            canvas.create_text(
                x,
                y + TRANSITION_LABEL_Y.get(transition, -32),
                text=TRANSITION_LABELS[transition],
                font=("Segoe UI", 9, "italic"),
                tags=tag,
            )
            if transition in enabled:
                canvas.tag_bind(
                    tag, "<Button-1>", lambda _event, t=transition: self.fire(t)
                )

        if enabled:
            self.status.set(f"{len(enabled)} transition(s) activable(s)")
        elif terminaison_correcte(self.marking):
            self.status.set("TERMINAISON CORRECTE")
        else:
            self.status.set("BLOCAGE")
        self.state_text.set(
            f"Tâches en attente : {self.marking['Q']}\n"
            f"Réussies : {self.marking['Done']}\n"
            f"Échecs : {self.marking['Fail']}\n"
            f"Budget restant : {self.marking['Bud']}\n"
            f"Tirs effectués : {len(self.history)}"
        )

    def append_analysis(self, title, action):
        self.stop_auto()
        output = StringIO()
        try:
            with redirect_stdout(output):
                action()
        except (AssertionError, RuntimeError, ValueError) as error:
            messagebox.showerror(title, str(error))
            return
        self.log.insert("end", f"\n--- {title} ---\n{output.getvalue()}\n")
        self.log.see("end")

    def analyse_t2(self):
        def report():
            states, arcs, parents = explorer()
            sources = {source for source, _, _ in arcs}
            sinks = [key for key in states if key not in sources]
            good = [
                key for key in sinks if terminaison_correcte(states[key])
            ]
            deadlocks = [key for key in sinks if key not in good]
            print("GRAPHE D'ACCESSIBILITE T5")
            print("Marquages accessibles :", len(states))
            print("Arcs :", len(arcs))
            print("Terminaisons correctes :", len(good))
            print("Blocages anormaux :", len(deadlocks))
            if deadlocks:
                target = min(deadlocks, key=lambda key: len(chemin(parents, key)))
                print("Sequence minimale :", " -> ".join(chemin(parents, target)))
            else:
                print("Aucun blocage anormal.")

        self.append_analysis("Diagnostic T2", report)

    def analyse_t3(self):
        def report():
            supervision.afficher_resultats()
            verification_t3.main()

        self.append_analysis("Supervision T3", report)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
