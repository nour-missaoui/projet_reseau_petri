

from collections import defaultdict, deque
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
from matplotlib.widgets import Button

T5_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(T5_DIR))                    # T5/model.py (variante)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m
from accessibilite import explorer, chemin, terminaison_correcte

# Dimensions des rectangles en coordonnees du graphe.
BOX_W = 10.8
BOX_H = 1.0
DX = 13.2
DY = 2.0


def formater(k):
    return "(" + ",".join(map(str, k)) + ")"


def preparer_donnees():
    vus, arcs, parents = explorer()
    source = tuple(m.M0[p] for p in m.P)
    profondeurs = {source: 0}
    file = deque([source])
    suivants = defaultdict(list)
    precedents = defaultdict(list)

    for a, t, b in arcs:
        suivants[a].append((t, b))
        precedents[b].append((a, t))

    while file:
        a = file.popleft()
        for t, b in suivants[a]:
            if b not in profondeurs:
                profondeurs[b] = profondeurs[a] + 1
                file.append(b)

    # Chaque niveau = meme nombre minimum de tirs depuis M0.
    niveaux = defaultdict(list)
    for k, d in profondeurs.items():
        niveaux[d].append(k)

    # Ordre deterministe (reduire des croisements avec l'ordre parent).
    rang = {source: 0}
    pos = {}
    for d in sorted(niveaux):
        noeuds = niveaux[d]
        if d:
            noeuds.sort(key=lambda k: (
                min((rang.get(a, 0) for a, _ in precedents[k]
                     if profondeurs.get(a) == d - 1), default=0), k
            ))
        n = len(noeuds)
        for i, k in enumerate(noeuds):
            rang[k] = i
            pos[k] = (d * DX, (n - 1) * DY / 2 - i * DY)

    puits = [k for k in vus if not suivants[k]]
    bonnes = {k for k in puits if terminaison_correcte(vus[k])}
    blocages = {k for k in puits if k not in bonnes}

    return {
        "vus": vus, "arcs": arcs, "parents": parents,
        "source": source, "pos": pos,
        "suivants": suivants, "precedents": precedents,
        "bonnes": bonnes, "blocages": blocages,
        "ordre": list(vus), "profondeurs": profondeurs,
    }


class GrapheInteractif:
    def __init__(self, data):
        self.d = data
        self.selection = None
        self.index = 0
        self.rectangles = {}
        self.rect_to_key = {}
        self.lignes = []
        self.etiquettes = []

        self.fig, self.ax = plt.subplots(figsize=(16, 9))
        self.fig.subplots_adjust(left=0.025, right=0.76, top=0.88, bottom=0.14)
        self.ax.set_aspect("auto")
        self.ax.axis("off")
        manager = getattr(self.fig.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title("T5/T2 - Graphe d'accessibilite interactif")

        self.fig.suptitle(
            f"T5/T2 - Graphe d'accessibilite - k={m.K}, r={m.R} | "
            f"{len(data['vus'])} marquages, {len(data['arcs'])} arcs",
            fontsize=13, weight="bold"
        )

        self._dessiner()
        self._controles()
        self.vue_ensemble()
        self.choisir(data["source"], centrer=False)

        self.fig.canvas.mpl_connect("pick_event", self._clic_noeud)
        self.fig.canvas.mpl_connect("scroll_event", self._molette)
        self.fig.canvas.mpl_connect("key_press_event", self._clavier)

    def _dessiner(self):
        pos = self.d["pos"]
        for a, t, b in self.d["arcs"]:
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            # Arc entre bords des rectangles, pas entre centres.
            # Courbure douce si l'arc ne suit pas directement un niveau.
            courbe = 0.08 if x2 <= x1 else 0.0
            fleche = FancyArrowPatch(
                (x1 + BOX_W / 2, y1), (x2 - BOX_W / 2, y2),
                arrowstyle="-|>", mutation_scale=9,
                linewidth=0.75, color="#a2a9b1", alpha=0.38,
                connectionstyle=f"arc3,rad={courbe}",
                zorder=1,
            )
            self.ax.add_patch(fleche)
            self.lignes.append((a, t, b, fleche))

        for k, (x, y) in pos.items():
            if k == self.d["source"]:
                couleur = "#cfe5ff"
            elif k in self.d["bonnes"]:
                couleur = "#c8f2d4"
            elif k in self.d["blocages"]:
                couleur = "#ffd6d6"
            else:
                couleur = "#ffffff"

            rect = FancyBboxPatch(
                (x - BOX_W / 2, y - BOX_H / 2), BOX_W, BOX_H,
                boxstyle="round,pad=0.1,rounding_size=0.14",
                fc=couleur, ec="#596575", lw=0.8, zorder=3,
                picker=True,
            )
            self.ax.add_patch(rect)
            self.rectangles[k] = rect
            self.rect_to_key[rect] = k
            self.ax.text(x, y, formater(k),
                         ha="center", va="center",
                         fontsize=7.6, color="#172331", zorder=4)

        self.ax.legend(handles=[
            Patch(fc="#cfe5ff", ec="gray", label="Initial"),
            Patch(fc="#c8f2d4", ec="gray", label="Terminaison correcte"),
            Patch(fc="#ffd6d6", ec="gray", label="Blocage"),
            Patch(fc="white", ec="gray", label="Intermediaire"),
        ], loc="upper left", bbox_to_anchor=(0, 1.045),
            ncol=4, fontsize=8, frameon=False)

    def _controles(self):
        self.fig.text(0.785, 0.84, "Marquage selectionne", fontsize=11,
                      weight="bold")
        self.fig.text(
            0.785, 0.825,
            "Ordre du vecteur :\n" + "|".join(m.P),
            fontsize=6, va="top", family="monospace", color="#334155",
        )
        self.detail = self.fig.text(
            0.785, 0.76, "", fontsize=9, va="top", family="monospace",
        )
        self.fig.text(
            0.785, 0.19,
            "Molette : zoom\n"
            "Clic sur un rectangle : selection\n"
            "← / → : marquage precedent / suivant\n"
            "Home : vue complete\n"
            "+ / - : zoom\n"
            "Dans la barre Matplotlib : deplacer / zoomer",
            fontsize=8.5, va="top", color="#4b5563",
        )

        commandes = [
            ("Vue complete", [0.03, 0.045, 0.12, 0.055], self.vue_ensemble),
            ("Zoom +", [0.17, 0.045, 0.10, 0.055], lambda e: self.zoom(0.60)),
            ("Zoom -", [0.285, 0.045, 0.10, 0.055], lambda e: self.zoom(1.6)),
            ("Precedent", [0.40, 0.045, 0.10, 0.055], lambda e: self.suivant(-1)),
            ("Suivant", [0.515, 0.045, 0.10, 0.055], lambda e: self.suivant(1)),
            ("Blocage", [0.63, 0.045, 0.10, 0.055], self.aller_blocage),
        ]
        self.boutons = []
        for titre, cadre, callback in commandes:
            ax_b = self.fig.add_axes(cadre)
            b = Button(ax_b, titre, color="#f1f5f9", hovercolor="#cbd5e1")
            b.on_clicked(callback)
            self.boutons.append(b)

    def _rafraichir_arcs(self):
        # Enlever les anciennes etiquettes des transitions.
        for etiquette in self.etiquettes:
            etiquette.remove()
        self.etiquettes.clear()

        k = self.selection
        for a, t, b, fleche in self.lignes:
            actif = (a == k or b == k)
            fleche.set_color("#1769aa" if actif else "#a2a9b1")
            fleche.set_alpha(0.95 if actif else 0.15)
            fleche.set_linewidth(1.65 if actif else 0.6)
            fleche.set_zorder(2 if actif else 1)

            if actif:
                x1, y1 = self.d["pos"][a]
                x2, y2 = self.d["pos"][b]
                etiquette = self.ax.text(
                    (x1+x2)/2, (y1+y2)/2 + 0.3,
                    t, ha="center", va="center", fontsize=8,
                    color="#09624b", weight="bold", zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white",
                              ec="none", alpha=0.88),
                )
                self.etiquettes.append(etiquette)

        for key, rect in self.rectangles.items():
            rect.set_linewidth(2.5 if key == k else 0.8)
            rect.set_edgecolor("#1d4ed8" if key == k else "#596575")
        self.fig.canvas.draw_idle()

    def choisir(self, k, centrer=True):
        self.selection = k
        self.index = self.d["ordre"].index(k)
        M = self.d["vus"][k]
        if k == self.d["source"]:
            categorie = "Initial"
        elif k in self.d["bonnes"]:
            categorie = "Terminaison correcte"
        elif k in self.d["blocages"]:
            categorie = "BLOCAGE"
        else:
            categorie = "Intermediaire"

        sorties = self.d["suivants"][k]
        entrees = self.d["precedents"][k]
        details = [
            f"Etat {self.index + 1}/{len(self.d['ordre'])}",
            f"Type : {categorie}",
            f"Profondeur BFS : {self.d['profondeurs'][k]}",
            f"Vecteur : {formater(k)}",
            "",
            "Places non nulles :",
        ]
        details.extend(f" {p}: {v}" for p, v in M.items() if v)
        details += ["", "Transitions sortantes :"]
        details.extend(f" {t}" for t, _ in sorties)
        if not sorties:
            details.append(" (aucune)")
        details += ["", f"Arcs entrants : {len(entrees)}"]
        self.detail.set_text("\n".join(details))
        self._rafraichir_arcs()

        if centrer:
            x, y = self.d["pos"][k]
            self.ax.set_xlim(x - 1.6 * DX, x + 1.6 * DX)
            self.ax.set_ylim(y - 3.5 * DY, y + 3.5 * DY)
            self.fig.canvas.draw_idle()

    def _clic_noeud(self, evenement):
        k = self.rect_to_key.get(evenement.artist)
        if k is not None:
            self.choisir(k)

    def vue_ensemble(self, event=None):
        xs = [x for x, y in self.d["pos"].values()]
        ys = [y for x, y in self.d["pos"].values()]
        self.ax.set_xlim(min(xs)-BOX_W, max(xs)+BOX_W)
        self.ax.set_ylim(min(ys)-DY, max(ys)+DY)
        self.fig.canvas.draw_idle()

    def zoom(self, facteur, centre=None):
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()
        cx, cy = centre if centre is not None else ((x0+x1)/2, (y0+y1)/2)
        self.ax.set_xlim(cx+(x0-cx)*facteur, cx+(x1-cx)*facteur)
        self.ax.set_ylim(cy+(y0-cy)*facteur, cy+(y1-cy)*facteur)
        self.fig.canvas.draw_idle()

    def _molette(self, event):
        if event.inaxes != self.ax:
            return
        centre = (event.xdata, event.ydata)
        if None in centre:
            return
        self.zoom(0.72 if event.button == "up" else 1.38, centre)

    def suivant(self, sens):
        self.choisir(self.d["ordre"][(self.index + sens) % len(self.d["ordre"])])

    def aller_blocage(self, event=None):
        if self.d["blocages"]:
            cible = min(self.d["blocages"],
                        key=lambda k: (self.d["profondeurs"][k], k))
            self.choisir(cible)

    def _clavier(self, event):
        if event.key == "right":
            self.suivant(1)
        elif event.key == "left":
            self.suivant(-1)
        elif event.key in ("home", "h"):
            self.vue_ensemble()
        elif event.key in ("+", "="):
            self.zoom(0.65)
        elif event.key == "-":
            self.zoom(1.5)


def dessiner_chemin_minimal(data):
    if not data["blocages"]:
        return
    cible = min(data["blocages"],
                key=lambda k: (data["profondeurs"][k], k))
    noeuds = [cible]
    labels = []
    courant = cible
    while data["parents"][courant] is not None:
        precedent, t = data["parents"][courant]
        labels.append(t)
        noeuds.append(precedent)
        courant = precedent
    noeuds.reverse()
    labels.reverse()

    fig, ax = plt.subplots(figsize=(15, 5))
    manager = getattr(fig.canvas, "manager", None)
    if manager is not None and hasattr(manager, "set_window_title"):
        manager.set_window_title("T5/T2 - Chemin minimal vers un blocage")
    ax.set_xlim(-7, (len(noeuds)-1)*13 + 7)
    ax.set_ylim(-3, 3)
    ax.axis("off")
    ax.set_title("Chemin minimal vers un blocage (vecteurs de marquage)", fontsize=13)

    for i, k in enumerate(noeuds):
        x = i * 13
        boite = FancyBboxPatch(
            (x-BOX_W/2, -0.5), BOX_W, 1,
            boxstyle="round,pad=0.1", fc=("#cfe5ff" if i == 0 else
                                           "#ffd6d6" if i == len(noeuds)-1 else
                                           "white"),
            ec="#334155", lw=1.2,
        )
        ax.add_patch(boite)
        ax.text(x, 0, formater(k), ha="center", va="center", fontsize=9)
        ax.text(x, -1.1, "Initial" if i == 0 else
                "BLOCAGE" if i == len(noeuds)-1 else "Intermediaire",
                ha="center", fontsize=10)
        if i < len(labels):
            nx = (i+1)*13
            ax.add_patch(FancyArrowPatch(
                (x+BOX_W/2+0.2, 0), (nx-BOX_W/2-0.2, 0),
                arrowstyle="-|>", mutation_scale=12, color="#334155", lw=1.4,
            ))
            ax.text((x+nx)/2, 0.65, labels[i], ha="center",
                    fontsize=10, color="#047857", weight="bold")
    return fig


def main():
    data = preparer_donnees()
    print("Marquages :", len(data["vus"]))
    print("Arcs :", len(data["arcs"]))
    print("Terminaisons correctes :", len(data["bonnes"]))
    print("Blocages :", len(data["blocages"]))
    print("Transitions :", ", ".join(m.T))
    interface = GrapheInteractif(data)
    dessiner_chemin_minimal(data)
    plt.show()  
    return interface


if __name__ == "__main__":
    main()
