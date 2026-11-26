
from __future__ import annotations

import argparse
from dataclasses import dataclass
from math import ceil
from typing import Optional

D = (3, 4, 6)
PLACE_DURATIONS = {
    'p11': 3, 'p12': 3,
    'p22': 4, 'p23': 4,
    'p33': 6, 'p31': 6,
}
TRANSITIONS = ('t1', 't2', 't3')
INPUTS = {
    't1': ('p11', 'p31'),
    't2': ('p12', 'p22'),
    't3': ('p23', 'p33'),
}
OUTPUTS = {
    't1': ('p11', 'p12'),
    't2': ('p22', 'p23'),
    't3': ('p33', 'p31'),
}
STAGE_NAMES = {'t1': 'Planification', 't2': 'Exécution', 't3': 'Vérification'}


@dataclass
class TimedToken:
    available_at: int
    # Un jeton initial de disponibilité de ressource peut agir dès t=0.


class TimedPetriNet:
    """Moteur déterministe de tirs immédiats, avec délais sur les places."""

    def __init__(self, k: int = 2):
        self.reset(k)

    def reset(self, k: int) -> None:
        if not isinstance(k, int) or k < 1:
            raise ValueError('k doit être un entier positif.')
        self.k = k
        self.time = 0
        self.places: dict[str, list[TimedToken]] = {p: [] for p in PLACE_DURATIONS}
        for p in ('p11', 'p22', 'p33'):
            self.places[p] = [TimedToken(0)]
        self.places['p31'] = [TimedToken(0) for _ in range(k)]
        self.history: list[tuple[int, str]] = []

    def ready_count(self, p: str) -> int:
        return sum(tok.available_at <= self.time for tok in self.places[p])

    def can_fire(self, transition: str) -> bool:
        return all(self.ready_count(p) >= 1 for p in INPUTS[transition])

    def enabled(self) -> list[str]:
        return [t for t in TRANSITIONS if self.can_fire(t)]

    def fire(self, transition: str) -> bool:
        if transition not in TRANSITIONS:
            raise ValueError('Transition inconnue : ' + transition)
        if not self.can_fire(transition):
            return False
        # Retirer un jeton disponible par place d'entrée.
        for p in INPUTS[transition]:
            idx = next(i for i, x in enumerate(self.places[p]) if x.available_at <= self.time)
            self.places[p].pop(idx)
        # Dépôt de jetons indisponibles pendant la durée de chaque place.
        for p in OUTPUTS[transition]:
            self.places[p].append(TimedToken(self.time + PLACE_DURATIONS[p]))
        self.history.append((self.time, transition))
        return True

    def next_time(self) -> Optional[int]:
        future = [tok.available_at for tokens in self.places.values()
                  for tok in tokens if tok.available_at > self.time]
        return min(future) if future else None

    def advance(self) -> Optional[int]:
        t = self.next_time()
        if t is not None:
            self.time = t
        return t

    def auto_step(self) -> Optional[str]:
        """Un seul tir ; si rien d'activé, avance au prochain événement."""
        enabled = self.enabled()
        if enabled:
            t = enabled[0]
            self.fire(t)
            return t
        if self.advance() is None:
            return None
        return 'time'

    def dates(self, transition: str) -> list[int]:
        return [time for time, t in self.history if t == transition]

    def conservation(self) -> bool:
        # Un jeton de la boucle des tâches se trouve dans p31, p12 ou p23.
        # Les trois capacités mono-serveur sont conservées séparément.
        return (sum(len(self.places[p]) for p in ('p31', 'p12', 'p23')) == self.k
                and all(len(self.places[p]) == 1 for p in ('p11', 'p22', 'p33')))


def verifier_moteur():
    """Test fonctionnel reproductible sans fenêtre graphique."""
    expected = {
        't1': [0, 3, 13, 19, 26, 32],
        't2': [3, 7, 16, 22, 29, 35],
        't3': [7, 13, 20, 26, 33, 39],
    }
    sim = TimedPetriNet(2)
    for _ in range(500):
        if all(len(sim.dates(t)) >= 6 for t in TRANSITIONS):
            break
        sim.auto_step()
        assert sim.conservation(), 'Conservation des jetons non respectée.'
    for t, dates in expected.items():
        actual = sim.dates(t)[:6]
        assert actual == dates, f'{t}: attendu {dates}; obtenu {actual}'
    assert max(D) == 6 and ceil(sum(D) / max(D)) == 3
    print('TEST T4 RÉUSSI : dates au plus tôt pour k=2 :')
    for t in TRANSITIONS:
        print(f'  {t} : {sim.dates(t)[:6]}')
    print('Conservation des tâches et des ressources : OK')


def lancer_interface():
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox
    except ImportError as e:
        raise RuntimeError('Tkinter est nécessaire pour l’interface graphique.') from e

    ROOT_BG = '#f3f6fb'
    TEXT = '#17243a'
    SECONDARY = '#53627b'
    PRIMARY = '#2563eb'
    READY = '#dff5e7'
    WAIT = '#fff1d2'
    DARK = '#334155'
    LINE = '#94a3b8'

    root = tk.Tk()
    root.title('T4 — Graphe d’événements temporisé : simulation interactive')
    root.geometry('1180x830')
    root.minsize(930, 680)
    root.configure(bg=ROOT_BG)

    sim = TimedPetriNet(2)
    playing = [False]
    after_id = [None]
    k_var = tk.IntVar(value=2)
    speed_var = tk.IntVar(value=600)
    status_var = tk.StringVar(value='Clique sur t1 pour lancer la première planification.')
    time_var = tk.StringVar()
    info_var = tk.StringVar()
    counter_var = tk.StringVar()

    header = tk.Frame(root, bg=ROOT_BG, padx=20, pady=12)
    header.pack(fill='x')
    tk.Label(header, text='T4  |  GRAPHE D’ÉVÉNEMENTS TEMPORISÉ',
             font=('Segoe UI', 17, 'bold'), bg=ROOT_BG, fg=TEXT).pack(anchor='w')
    tk.Label(header, text='Tirs manuels, jetons temporisés, temps simulé et débit',
             font=('Segoe UI', 10), bg=ROOT_BG, fg=SECONDARY).pack(anchor='w')

    controls = tk.Frame(root, bg='white', padx=14, pady=10)
    controls.pack(fill='x', padx=18, pady=(0, 10))
    tk.Label(controls, text='Tâches en boucle k :', bg='white', fg=TEXT).pack(side='left')
    spin = tk.Spinbox(controls, from_=1, to=12, textvariable=k_var, width=4,
                     font=('Segoe UI', 11), justify='center')
    spin.pack(side='left', padx=(7, 13))

    body = tk.Frame(root, bg=ROOT_BG)
    body.pack(fill='both', expand=True, padx=18)

    left = tk.Frame(body, bg='white')
    left.pack(side='left', fill='both', expand=True, padx=(0, 10))
    canvas = tk.Canvas(left, bg='white', highlightthickness=0, width=760, height=490)
    canvas.pack(fill='both', expand=True)

    right = tk.Frame(body, bg='white', width=310, padx=12, pady=12)
    right.pack(side='right', fill='y')
    right.pack_propagate(False)
    tk.Label(right, text='ÉTAT DE LA SIMULATION', font=('Segoe UI', 12, 'bold'),
             bg='white', fg=TEXT).pack(anchor='w', pady=(0, 8))
    tk.Label(right, textvariable=time_var, font=('Segoe UI', 16, 'bold'),
             bg='white', fg=PRIMARY).pack(anchor='w', pady=5)
    tk.Label(right, textvariable=counter_var, justify='left', font=('Consolas', 10),
             bg='white', fg=TEXT).pack(anchor='w', pady=8)
    ttk.Separator(right).pack(fill='x', pady=8)
    tk.Label(right, text='Démarrages des étapes', font=('Segoe UI', 10, 'bold'),
             bg='white', fg=TEXT).pack(anchor='w')
    tk.Label(right, textvariable=info_var, justify='left', wraplength=280,
             font=('Consolas', 10), bg='white', fg=SECONDARY).pack(anchor='w', pady=6)
    ttk.Separator(right).pack(fill='x', pady=8)
    tk.Label(right, text='JOURNAL DES ÉVÉNEMENTS', font=('Segoe UI', 10, 'bold'),
             bg='white', fg=TEXT).pack(anchor='w')
    log = tk.Text(right, height=17, width=36, bg='#f8fafc', fg=TEXT,
                  font=('Consolas', 9), relief='flat', padx=8, pady=8, state='disabled')
    log.pack(fill='both', expand=True, pady=5)

    footer = tk.Frame(root, bg=ROOT_BG, padx=19, pady=12)
    footer.pack(fill='x')
    tk.Label(footer, textvariable=status_var, bg=ROOT_BG, fg=SECONDARY,
             font=('Segoe UI', 10), wraplength=1050, justify='left').pack(anchor='w')

    def journal(msg: str):
        log.config(state='normal')
        log.insert('end', msg + '\n')
        log.see('end')
        log.config(state='disabled')

    def arrow(x1, y1, x2, y2, color=LINE, width=2, tags=()):
        canvas.create_line(x1, y1, x2, y2, arrow=tk.LAST,
                           arrowshape=(10, 11, 4), fill=color, width=width,
                           tags=tags)

    # Coordonnées dans une zone virtuelle fixe, rendue extensible par mise à l'échelle.
    WIDTH, HEIGHT = 810, 490
    place_positions = {
        'p11': (126, 365), 'p22': (409, 365), 'p33': (692, 365),
        'p12': (267, 225), 'p23': (550, 225), 'p31': (409, 82),
    }
    tr_positions = {'t1': (126, 225), 't2': (409, 225), 't3': (692, 225)}

    def draw():
        canvas.delete('all')
        actual_w = max(canvas.winfo_width(), 500)
        actual_h = max(canvas.winfo_height(), 400)
        scale = min(actual_w / WIDTH, actual_h / HEIGHT)
        ox = (actual_w - WIDTH * scale)/2
        oy = (actual_h - HEIGHT * scale)/2

        def xy(p):
            return (ox + p[0] * scale, oy + p[1] * scale)

        canvas.create_text(*xy((405, 24)), text='CIRCULATION DES TÂCHES ET CAPACITÉS MONO-SERVEUR',
                           font=('Segoe UI', max(10, int(12*scale)), 'bold'), fill=TEXT)

        # Arcs du flux des tâches
        for a,b in [('t1','p12'),('p12','t2'),('t2','p23'),('p23','t3')]:
            p1=tr_positions.get(a,place_positions.get(a))
            p2=tr_positions.get(b,place_positions.get(b))
            x1,y1=xy(p1); x2,y2=xy(p2)
            sign=1 if x2>x1 else -1
            dist1=(10 if a.startswith('t') else 26)*scale
            dist2=(10 if b.startswith('t') else 26)*scale
            arrow(x1+sign*dist1,y1,x2-sign*dist2,y2)

        # Retour t3 -> p31 -> t1, avec lignes courbées et flèches.
        x3,y3=xy(tr_positions['t3']); xr,yr=xy(place_positions['p31']); x1,y1=xy(tr_positions['t1'])
        canvas.create_line(x3,y3-14*scale,x3,(100*scale)+oy,xr+29*scale,yr,
                           smooth=True, width=2, fill=LINE, arrow=tk.LAST)
        canvas.create_line(xr-29*scale,yr,x1,(100*scale)+oy,x1,y1-14*scale,
                           smooth=True, width=2, fill=LINE, arrow=tk.LAST)

        # Boucles propres de capacité (transition -> place -> transition).
        for t,p in [('t1','p11'),('t2','p22'),('t3','p33')]:
            tx,ty=xy(tr_positions[t]); px,py=xy(place_positions[p])
            off=45*scale
            canvas.create_line(tx-12*scale,ty+9*scale,tx-off,ty+50*scale,
                               px-off,py-12*scale,px-20*scale,py,
                               smooth=True, fill=LINE, width=2, arrow=tk.LAST)
            canvas.create_line(px+20*scale,py,px+off,py-12*scale,
                               tx+off,ty+50*scale,tx+12*scale,ty+9*scale,
                               smooth=True, fill=LINE, width=2, arrow=tk.LAST)

        # Places : le total reste affiché même si certains jetons ne sont pas encore disponibles.
        for p,position in place_positions.items():
            x,y=xy(position)
            r=24*scale
            total=len(sim.places[p]); ready=sim.ready_count(p)
            fill=READY if total and ready==total else WAIT if total else '#f8fafc'
            canvas.create_oval(x-r,y-r,x+r,y+r,fill=fill,outline='#64748b',width=2)
            canvas.create_text(x,y,text=f'{ready}/{total}',fill=TEXT,
                               font=('Segoe UI',max(9,int(12*scale)),'bold'))
            canvas.create_text(x,y+40*scale,text=f'{p}   d={PLACE_DURATIONS[p]}',
                               fill=SECONDARY,font=('Segoe UI',max(8,int(10*scale))))
            future=sorted(z.available_at for z in sim.places[p] if z.available_at>sim.time)
            if future:
                txt='prêt à t=' + ','.join(map(str,future[:4])) + ('…' if len(future)>4 else '')
                canvas.create_text(x,y+57*scale,text=txt,fill='#9a6700',
                                   font=('Segoe UI',max(7,int(9*scale))))

        # Transitions interactives.
        for t,position in tr_positions.items():
            x,y=xy(position)
            active=sim.can_fire(t)
            color='#16a34a' if active else DARK
            box=(x-12*scale,y-20*scale,x+12*scale,y+20*scale)
            canvas.create_rectangle(*box,fill=color,outline=color,
                                    tags=(f'transition_{t}','transition'))
            canvas.create_text(x,y-37*scale,text=t,fill=TEXT,
                               font=('Segoe UI',max(11,int(13*scale)),'bold'))
            canvas.create_text(x,y+42*scale,text=STAGE_NAMES[t],fill=PRIMARY,
                               font=('Segoe UI',max(9,int(11*scale)),'bold'))
            canvas.create_text(x,y+58*scale,text=f'd={D[int(t[-1])-1]}',fill=SECONDARY,
                               font=('Segoe UI',max(9,int(10*scale))))
            canvas.tag_bind(f'transition_{t}', '<Button-1>', lambda e, selected=t: user_fire(selected))

        canvas.create_text(*xy((405,465)),
                           text='VERT : transition activable    |    place : jetons disponibles / jetons totaux',
                           fill=SECONDARY,font=('Segoe UI',max(9,int(10*scale))))

        time_var.set(f'Temps simulé : t = {sim.time}')
        counter_var.set(f'k = {sim.k}\n'
                        f'λ(k) = {max(max(D),sum(D)/sim.k):.3g}\n'
                        f'Débit = {1/max(max(D),sum(D)/sim.k):.4f}\n'
                        f'k minimal (saturation) = 3')
        info_var.set('\n'.join(
            f'{t} : {sim.dates(t)[-6:]}' for t in TRANSITIONS
        ))
        assert sim.conservation(), 'Les invariants de jetons ont été violés.'

    def user_fire(t):
        if sim.fire(t):
            journal(f't={sim.time:>3} | tir {t} ({STAGE_NAMES[t]})')
            status_var.set(f'{t} a tiré à t={sim.time}. Les jetons créés deviennent disponibles après leur délai.')
        else:
            need=', '.join(f'{p}: {sim.ready_count(p)} disponible(s)' for p in INPUTS[t])
            status_var.set(f'{t} non activable à t={sim.time} : {need}. Avance le temps si nécessaire.')
        draw()

    def step():
        what=sim.auto_step()
        if what == 'time':
            journal(f'──── Temps avancé à t={sim.time} ────')
            status_var.set(f'Nouveaux jetons disponibles à t={sim.time}.')
        elif what:
            journal(f't={sim.time:>3} | tir {what} ({STAGE_NAMES[what]})')
            status_var.set(f'Tir automatique de {what} à t={sim.time}.')
        else:
            status_var.set('Plus aucun événement possible.')
        draw()

    def advance_time():
        nxt=sim.advance()
        if nxt is None:
            status_var.set('Aucune nouvelle disponibilité à venir.')
        else:
            journal(f'──── Temps avancé à t={nxt} ────')
            status_var.set(f'Temps avancé à {nxt}. Clique sur une transition verte.')
        draw()

    def pause():
        playing[0]=False
        if after_id[0] is not None:
            root.after_cancel(after_id[0]);after_id[0]=None

    def auto_tick():
        after_id[0]=None
        if not playing[0]:
            return
        step()
        after_id[0]=root.after(speed_var.get(),auto_tick)

    def toggle_auto():
        if playing[0]:
            pause();btn_auto.config(text='▶ Lecture automatique')
        else:
            playing[0]=True
            btn_auto.config(text='⏸ Pause')
            auto_tick()

    def reset():
        pause()
        btn_auto.config(text='▶ Lecture automatique')
        try:
            k=int(k_var.get())
            if k<1 or k>12: raise ValueError()
        except (ValueError,tk.TclError):
            messagebox.showerror('Paramètre invalide','Choisis un nombre entier de tâches entre 1 et 12.')
            return
        sim.reset(k)
        log.config(state='normal');log.delete('1.0','end');log.config(state='disabled')
        journal(f'Réinitialisation : k={k}, d=(3,4,6)')
        status_var.set('Réseau réinitialisé. Clique sur une transition verte pour tirer.')
        draw()

    def demo():
        pause();btn_auto.config(text='▶ Lecture automatique')
        sim.reset(2)
        k_var.set(2)
        log.config(state='normal');log.delete('1.0','end');log.config(state='disabled')
        count=0
        for _ in range(120):
            if len(sim.dates('t1'))>=6:
                break
            result=sim.auto_step()
            if result is None:break
            count+=1
        journal('Démo k=2 : six départs de planification :')
        journal('t1 : ' + str(sim.dates('t1')[:6]))
        journal('Attendu : [0, 3, 13, 19, 26, 32]')
        status_var.set('Démonstration T4 calculée. Voir les dates de t1 dans le panneau de droite.')
        draw()

    button_options={'font':('Segoe UI',9),'padx':11,'pady':6,'relief':'flat','cursor':'hand2'}
    tk.Button(controls,text='↺ Réinitialiser',command=reset,bg='#e2e8f0',fg=TEXT,**button_options).pack(side='left',padx=4)
    tk.Button(controls,text='▶ Un pas',command=step,bg=PRIMARY,fg='white',**button_options).pack(side='left',padx=4)
    tk.Button(controls,text='⏭ Temps suivant',command=advance_time,bg='#e2e8f0',fg=TEXT,**button_options).pack(side='left',padx=4)
    btn_auto=tk.Button(controls,text='▶ Lecture automatique',command=toggle_auto,bg='#dcfce7',fg='#166534',**button_options)
    btn_auto.pack(side='left',padx=4)
    tk.Button(controls,text='Démo k=2',command=demo,bg='#fef3c7',fg='#92400e',**button_options).pack(side='left',padx=4)
    tk.Label(controls,text='Vitesse :',bg='white',fg=SECONDARY).pack(side='left',padx=(14,2))
    ttk.Combobox(controls,textvariable=speed_var,values=(150,300,600,1000),width=5,state='readonly').pack(side='left')

    def on_close():
        pause()
        root.destroy()
    root.protocol('WM_DELETE_WINDOW',on_close)
    canvas.bind('<Configure>',lambda event:draw())
    reset()
    root.mainloop()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description='Interface de performance du graphe temporisé T4')
    parser.add_argument('--test',action='store_true',help='Test du moteur sans interface graphique')
    args=parser.parse_args()
    if args.test:
        verifier_moteur()
    else:
        lancer_interface()
