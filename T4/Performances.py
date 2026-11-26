
from dataclasses import dataclass
from math import ceil, isclose
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch

D = (3, 4, 6)
K_PERSONNALISE = 3
K_DEMANDE_DATES = 2
N_AFFICHES = 6  # n = 0,...,5
N_SIMULATION = 36

@dataclass(frozen=True)
class Circuit:
    nom: str
    places: str
    duree: int
    jetons: int


def circuits(k):
    return [
        Circuit('Etape 1 (mono-serveur)', 'p11', D[0], 1),
        Circuit('Etape 2 (mono-serveur)', 'p22', D[1], 1),
        Circuit('Etape 3 (mono-serveur)', 'p33', D[2], 1),
        Circuit('Boucle des k taches', 'p12, p23, p31', sum(D), k),
    ]

#nous dit à quel rythme le système peut traiter des tâches en régime permanent.
def temps_cycle(k):
    if not isinstance(k, int) or k < 1:
        raise ValueError('k doit etre un entier >= 1')
    return max(max(D), sum(D) / k)

#cherche quel circuit impose le temps de cycle du système.
def etat_critique(k):
    lam = temps_cycle(k)
    return [c.nom for c in circuits(k) if isclose(c.duree / c.jetons, lam)]

#calcule les instants auxquels les différentes étapes peuvent commencer.
def dates_au_plus_tot(k, n):
   
    if k < 1 or n < 1:
        raise ValueError('k et n doivent etre positifs')
    t1, t2, t3 = [], [], []
    d1, d2, d3 = D
    for i in range(n):
        libre_1 = t1[i-1] + d1 if i else 0
        disponible_tache = t3[i-k] + d3 if i >= k else 0
        debut_1 = max(libre_1, disponible_tache)
        t1.append(debut_1)

        libre_2 = t2[i-1] + d2 if i else 0
        debut_2 = max(debut_1 + d1, libre_2)
        t2.append(debut_2)

        libre_3 = t3[i-1] + d3 if i else 0
        debut_3 = max(debut_2 + d2, libre_3)
        t3.append(debut_3)
    return t1, t2, t3

#effectue des tests automatiques pour vérifier que les calculs sont cohérents.
def valider():
    assert isclose(temps_cycle(2), 6.5)
    assert isclose(temps_cycle(3), 6.0)
    assert isclose(temps_cycle(1), 13)
    assert ceil(sum(D) / max(D)) == 3
    a, b, c = dates_au_plus_tot(2, 6)
    assert a == [0, 3, 13, 19, 26, 32], (a, b, c)
    for k in (1, 2, 3, 4, 6):
        s1, s2, s3 = dates_au_plus_tot(k, N_SIMULATION)
        for i in range(N_SIMULATION):
            assert s2[i] >= s1[i] + D[0]
            assert s3[i] >= s2[i] + D[1]
            if i:
                assert s1[i] >= s1[i-1] + D[0]
                assert s2[i] >= s2[i-1] + D[1]
                assert s3[i] >= s3[i-1] + D[2]
            if i >= k:
                assert s1[i] >= s3[i-k] + D[2]
        
        assert isclose((s1[-1] - s1[-1-k]) / k, temps_cycle(k), abs_tol=1e-9)
    print('Tests de coherence et cadence max-plus : OK')

#afficher clairement tous les résultats calculés par les fonctions précédentes.
def afficher_calculs():
    print('=== T4 — PERFORMANCE / GRAPHE D EVENEMENTS TEMPORISE ===')
    print('Durees : d1=3 (planification), d2=4 (execution), d3=6 (verification)')
    print('Circuits pour k =', K_PERSONNALISE)
    for c in circuits(K_PERSONNALISE):
        print(f'  {c.nom:27s} : duree={c.duree:2d}, jetons={c.jetons}, rapport={c.duree/c.jetons:.3g}')
    print('Temps de cycle lambda(k) = max(3,4,6,13/k) = max(6,13/k)')
    print('k personnalise =', K_PERSONNALISE, '| lambda =', temps_cycle(K_PERSONNALISE))
    print('Circuits critiques :', ', '.join(etat_critique(K_PERSONNALISE)))
    print('Debit maximal :', 1 / temps_cycle(K_PERSONNALISE), 'tache/unite de temps')
    kmin = ceil(sum(D) / max(D))
    print('Nombre minimal de jetons saturant le debit :', kmin)
    print('\nDates de debut au plus tot (k=2, n=0..5) :')
    a, b, c = dates_au_plus_tot(K_DEMANDE_DATES, N_AFFICHES)
    print(' n | t1 (planif.) | t2 (execution) | t3 (verification)')
    for i, row in enumerate(zip(a, b, c)):
        print(f'{i:2d} | {row[0]:12d} | {row[1]:14d} | {row[2]:17d}')
    print('Circuit critique k=2 :', ', '.join(etat_critique(2)))


""" def tracer_graphe_evenements(k=K_PERSONNALISE):
   
    fig, ax = plt.subplots(figsize=(13, 6))
    fig.canvas.manager.set_window_title(' Graphe d evenements temporise')
    ax.set_xlim(-1.5, 12.8)
    ax.set_ylim(-2.8, 5.0)
    ax.set_aspect('equal')
    ax.axis('off')
    pos = {'t1':(1.2, 0), 't2':(5.4,0), 't3':(9.6,0)}
    place_pos = {'p12':(3.3,0), 'p23':(7.5,0), 'p31':(5.4,3.45),
                 'p11':(1.2,-1.8), 'p22':(5.4,-1.8), 'p33':(9.6,-1.8)}
    def arrow(a,b,color='#5b6474',rad=0):
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,
                        lw=1.5,color=color,connectionstyle=f'arc3,rad={rad}',zorder=1))
    for key,x in pos.items():
        ax.add_patch(Rectangle((x[0]-0.10,x[1]-0.36),0.20,0.72,fc='#334155',zorder=3))
        ax.text(x[0],x[1]+0.57,key,fontweight='bold',ha='center')
    for p,(x,y) in place_pos.items():
        ax.add_patch(Circle((x,y),0.30,fc='white',ec='#1e293b',lw=1.5,zorder=4))
        tokens = k if p=='p31' else (1 if p in ('p11','p22','p33') else 0)
        ax.text(x,y,str(tokens) if tokens else '',ha='center',va='center',fontsize=11,fontweight='bold',zorder=5)
        duration = {'p12':D[0],'p23':D[1],'p31':D[2],
                    'p11':D[0],'p22':D[1],'p33':D[2]}[p]
        ax.text(x,y-0.52,f'{p} (d={duration})',ha='center',fontsize=9)
   
    arrow((1.35,0),(2.97,0)); arrow((3.63,0),(5.25,0))
    arrow((5.55,0),(7.17,0)); arrow((7.83,0),(9.45,0))
  
    arrow((9.65,0.40),(5.65,3.30),rad=-0.17)
    arrow((5.08,3.45),(1.15,0.40),rad=-0.17)
   
    for t,p in [('t1','p11'),('t2','p22'),('t3','p33')]:
        x,_=pos[t]; _,y=place_pos[p]
        arrow((x-0.08,-0.38),(x-0.18,y+0.27),rad=0.10)
        arrow((x+0.18,y+0.27),(x+0.08,-0.38),rad=0.10)
    labels=['Planification','Execution','Verification']
    for (t,(x,y)),label in zip(pos.items(),labels):
        ax.text(x,1.3,label,ha='center',fontweight='bold',color='#1d4ed8')
    ax.text(5.4,4.55,f'T4 — Graphe d evenements temporise | k={k}',ha='center',fontsize=14,fontweight='bold')
    ax.text(5.4,-2.63,'p12, p23, p31 : circulation des taches ; p11, p22, p33 : capacite mono-serveur',
            ha='center',fontsize=9,color='#475569')
    return fig """


def tracer_dates_et_cadence():
    fig, (ax1, ax2) = plt.subplots(1,2,figsize=(13,5))
    fig.canvas.manager.set_window_title('T4 - Dates et temps de cycle')
    t1, t2, t3 = dates_au_plus_tot(2,N_AFFICHES)
    ax1.plot(range(N_AFFICHES),t1,'o-',label='Etape 1 : planification')
    ax1.plot(range(N_AFFICHES),t2,'s-',label='Etape 2 : execution')
    ax1.plot(range(N_AFFICHES),t3,'^-',label='Etape 3 : verification')
    ax1.set(xlabel='Indice de tache n (k=2)',ylabel='Date de debut au plus tot',title='Dates de tir n=0..5')
    ax1.grid(alpha=.3);ax1.legend(fontsize=8)
    ks=list(range(1,9))
    lam=[temps_cycle(k) for k in ks]
    ax2.plot(ks,lam,'o-',label='Temps de cycle lambda(k)')
    ax2.axhline(max(D),ls='--',color='gray',label='Goulot : 6')
    ax2.axvline(ceil(sum(D)/max(D)),ls=':',color='gray',label='Saturation : k=3')
    ax2.set(xlabel='Nombre de taches k',ylabel='Temps de cycle par tache',
            title='Saturation du debit',xticks=ks)
    ax2.grid(alpha=.3);ax2.legend(fontsize=8)
    fig.tight_layout()
    return fig


if __name__=='__main__':
    valider()
    afficher_calculs()
    #tracer_graphe_evenements(K_PERSONNALISE)
    tracer_dates_et_cadence()
    plt.show()
