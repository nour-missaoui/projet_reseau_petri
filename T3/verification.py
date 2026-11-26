
from collections import defaultdict, deque
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'T1'))
sys.path.insert(0, str(ROOT / 'T3'))

import model as m
import moniteur as sup


def correct(M):
   
    return (
        M['Done'] + M['Fail'] == m.K
        and M['Q'] == 0 and M['Res'] == 0
        and M['A1_idle'] == 1 and M['A2_idle'] == 1
        and M['A1_Tool'] == 0 and M['A1_TM'] == 0
        and M['A2_Mem'] == 0 and M['A2_MT'] == 0
        and M['Tool'] == 1 and M['Mem'] == 1
    )


def explore(places, transitions, m0, pre, post, inhib):
    
    def key(M):
        return tuple(M[p] for p in places)

    init = key(m0)
    states = {init: dict(m0)}
    queue = deque([init])
    arcs = []
    parents = {init: None}
    while queue:
        src = queue.popleft()
        M = states[src]
        for t in transitions:
            if not all(M[p] >= v for p,v in pre[t].items()):
                continue
            if not all(M[p] < v for p,v in inhib.get(t, {}).items()):
                continue
            N = dict(M)
            for p,v in pre[t].items(): N[p] -= v
            for p,v in post[t].items(): N[p] += v
            assert all(v >= 0 for v in N.values())
            dst = key(N)
            arcs.append((src,t,dst))
            if dst not in states:
                if len(states) >= 200_000:
                    raise RuntimeError('Limite des marquages atteinte')
                states[dst] = N
                parents[dst] = (src,t)
                queue.append(dst)
    sources = {src for src,_,_ in arcs}
    sinks = [k for k in states if k not in sources]
    good = [k for k in sinks if correct(states[k])]
    bad = [k for k in sinks if not correct(states[k])]
    return {'states':states,'arcs':arcs,'sinks':sinks,'good':good,'bad':bad,'parents':parents}


def safe_coaccessible(graph):
    """Etats dont au moins une sequence conduit a une terminaison correcte."""
    predecessors = defaultdict(set)
    for a,_,b in graph['arcs']:
        predecessors[b].add(a)
    visited = set(graph['good'])
    queue = deque(graph['good'])
    while queue:
        s=queue.popleft()
        for p in predecessors[s]:
            if p not in visited:
                visited.add(p)
                queue.append(p)
    return visited


def shortest_path(graph, target):
    seq=[]
    while graph['parents'][target] is not None:
        target,t=graph['parents'][target]
        seq.append(t)
    return list(reversed(seq))


def main():
    original = explore(m.P, m.T, m.M0, m.pre, m.post, m.inhib)

    pre_sup = {t:dict(m.pre[t]) for t in m.T}
    post_sup = {t:dict(m.post[t]) for t in m.T}
    for j,t in enumerate(m.T):
        if int(sup.pre_pc[j]) > 0:
            pre_sup[t]['pc'] = int(sup.pre_pc[j])
        if int(sup.post_pc[j]) > 0:
            post_sup[t]['pc'] = int(sup.post_pc[j])

    supervised = explore(sup.P_sup,sup.T_sup,sup.M0_sup_dict,
                         pre_sup,post_sup,m.inhib)

    # Egalite des marquages projetes sur les 13 places du modele original.
    projected = {tuple(M[p] for p in m.P)
                 for M in supervised['states'].values()}
    assert projected <= set(original['states'])

    # Invariant et contrainte verifies sur tout le graphe supervise.
    for M in supervised['states'].values():
        assert M['A1_Tool']+M['A2_Mem']+M['pc'] == sup.b
        assert M['A1_Tool']+M['A2_Mem'] <= sup.b

    safe = safe_coaccessible(original)
    # Seulement si les etats supervises sont coaccessibles, calculer
    # une permissivite relative aux etats coaccessibles.
    projected_safe = projected & safe
    permissivite = len(projected_safe) / len(safe) if safe else 0

    print('=== T3.4 : VERIFICATION DU RESEAU SUPERVISE ===')
    print(f"Reseau initial    : {len(original['states'])} marquages, {len(original['arcs'])} arcs")
    print(f"Reseau supervise  : {len(supervised['states'])} marquages, {len(supervised['arcs'])} arcs")
    print()
    print(f"Terminaisons initiales   : {len(original['good'])}")
    print(f"Blocages initiaux        : {len(original['bad'])}")
    print(f"Terminaisons supervisees : {len(supervised['good'])}")
    print(f"Blocages supervises      : {len(supervised['bad'])}")
    print(f"Projection sans pc       : {len(projected)} marquages distincts")
    print('Contrainte et invariant : verifies sur tous les marquages supervises')
    print()
    print('Definition choisie : marquage sur = marquage initial pouvant encore')
    print('atteindre au moins une terminaison correcte (coaccessibilite).')
    print(f'Marquages surs initiaux                 : {len(safe)}')
    print(f'Marquages surs conserves par moniteur : {len(projected_safe)}')
    print(f'Permissivite = {len(projected_safe)} / {len(safe)} = {100*permissivite:.2f} %')
    print(f'Marquages supervises non coaccessibles : {len(projected-safe)}')
    if supervised['bad']:
        print('ATTENTION: blocages anormaux encore presents !')
        for k in supervised['bad']:
            print(' Marquage:',supervised['states'][k])
            print(' Sequence :',' -> '.join(shortest_path(supervised,k)))
    else:
        print('Aucun blocage anormal dans le reseau supervise.')
    if projected-safe:
        print('ATTENTION : certains marquages supervises ne peuvent pas terminer.')
    print('T3.4 TERMINE')

if __name__ == '__main__':
    main()
