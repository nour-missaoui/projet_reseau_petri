"""Vérification indépendante des chiffres du rapport (mini-projet MAS).

Le réseau est recodé ICI à partir de l'énoncé : ce script n'importe AUCUN fichier du projet
(T1..T5). Il recalcule : graphe d'accessibilité, blocages, plus court chemin, P-semi-flots
(algorithme de Farkas réécrit), siphons / trappes, supervision par moniteur, variante, et T4.
Usage : python verification_independante.py
"""
from collections import deque, Counter, defaultdict
from itertools import combinations
from math import gcd
from fractions import Fraction

K, R = 3, 1
RESULTS = []


def check(name, got, expected):
    ok = got == expected
    RESULTS.append(ok)
    print(("OK   " if ok else "FAUX ") + f"{name}: obtenu={got} attendu={expected}")


# ---------------------------------------------------------------- réseau
def build(order2="MT", monitor=False):
    """order2 'MT' : A2 prend Mem puis Tool (cas de base) ; 'TM' : Tool puis Mem (variante)."""
    P = ["Q", "A1_idle", "A1_Tool", "A1_TM", "A2_idle", "A2_x", "A2_xy",
         "Tool", "Mem", "Res", "Bud", "Done", "Fail"]
    f2, s2 = ("Mem", "Tool") if order2 == "MT" else ("Tool", "Mem")
    pre = {"a1_tool": {"Q": 1, "A1_idle": 1, "Tool": 1}, "a1_mem": {"A1_Tool": 1, "Mem": 1},
           "a1_fin": {"A1_TM": 1}, "a2_1": {"Q": 1, "A2_idle": 1, f2: 1},
           "a2_2": {"A2_x": 1, s2: 1}, "a2_fin": {"A2_xy": 1},
           "v_accept": {"Res": 1}, "v_retry": {"Res": 1, "Bud": 1}, "v_abandon": {"Res": 1}}
    post = {"a1_tool": {"A1_Tool": 1}, "a1_mem": {"A1_TM": 1},
            "a1_fin": {"A1_idle": 1, "Tool": 1, "Mem": 1, "Res": 1},
            "a2_1": {"A2_x": 1}, "a2_2": {"A2_xy": 1},
            "a2_fin": {"A2_idle": 1, "Tool": 1, "Mem": 1, "Res": 1},
            "v_accept": {"Done": 1}, "v_retry": {"Q": 1}, "v_abandon": {"Fail": 1}}
    inh = {"v_abandon": {"Bud": 1}}
    M0 = {p: 0 for p in P}
    M0.update(Q=K, A1_idle=1, A2_idle=1, Tool=1, Mem=1, Bud=R)
    if monitor:   # moniteur : M(A1_Tool) + M(A2_x) <= 1  (A2_x = A2 a pris sa 1re ressource)
        P = P + ["pc"]; M0["pc"] = 1
        pre["a1_tool"]["pc"] = 1; post["a1_mem"]["pc"] = 1
        pre["a2_1"]["pc"] = 1; post["a2_2"]["pc"] = 1
    return P, pre, post, inh, M0


def explore(net):
    P, pre, post, inh, M0 = net
    ix = {p: i for i, p in enumerate(P)}
    m0 = tuple(M0[p] for p in P)

    def enabled(M, t):
        return (all(M[ix[p]] >= w for p, w in pre[t].items())
                and all(M[ix[p]] < w for p, w in inh.get(t, {}).items()))

    def fire(M, t):
        N = list(M)
        for p, w in pre[t].items(): N[ix[p]] -= w
        for p, w in post[t].items(): N[ix[p]] += w
        return tuple(N)

    dist = {m0: 0}; dq = deque([m0]); arcs = []
    while dq:
        M = dq.popleft()
        for t in pre:
            if enabled(M, t):
                N = fire(M, t); arcs.append((M, t, N))
                if N not in dist: dist[N] = dist[M] + 1; dq.append(N)
    return ix, m0, dist, arcs


def analyse(net, label):
    P, pre, post, inh, M0 = net
    ix, m0, dist, arcs = explore(net)
    succ = defaultdict(list)
    pred = defaultdict(list)
    for a, t, b in arcs: succ[a].append((t, b)); pred[b].append(a)
    dead = [M for M in dist if not succ[M]]
    g = lambda M, p: M[ix[p]]
    correct = lambda M: (g(M, "Done") + g(M, "Fail") == K and g(M, "Q") == 0 and g(M, "Res") == 0
                         and g(M, "A1_idle") == 1 and g(M, "A2_idle") == 1
                         and g(M, "Tool") == 1 and g(M, "Mem") == 1)
    good = [M for M in dead if correct(M)]; bad = [M for M in dead if not correct(M)]
    co = set(good); dq = deque(good)
    while dq:
        N = dq.popleft()
        for M in pred[N]:
            if M not in co: co.add(M); dq.append(M)
    print(f"\n===== {label} =====")
    return dict(P=P, ix=ix, m0=m0, dist=dist, arcs=arcs, succ=succ, dead=dead, good=good, bad=bad, co=co)


# ---------------------------------------------------------------- Farkas
def farkas(C, nrows, ncols):
    """P-semi-flots minimaux : lignes y >= 0 avec y^T C = 0 (algorithme de Farkas)."""
    rows = [(list(C[i]), [1 if j == i else 0 for j in range(nrows)]) for i in range(nrows)]
    for j in range(ncols):
        keep = [r for r in rows if r[0][j] == 0]
        pos = [r for r in rows if r[0][j] > 0]; neg = [r for r in rows if r[0][j] < 0]
        for a in pos:
            for b in neg:
                ca, cb = a[0][j], -b[0][j]
                l = ca * cb // gcd(ca, cb)
                ma, mb = l // ca, l // cb
                c = [ma * x + mb * y for x, y in zip(a[0], b[0])]
                y = [ma * x + mb * z for x, z in zip(a[1], b[1])]
                gg = 0
                for v in c + y: gg = gcd(gg, abs(v))
                if gg > 1: c = [v // gg for v in c]; y = [v // gg for v in y]
                keep.append((c, y))
        # ne garder que les supports minimaux
        sup = [frozenset(i for i, v in enumerate(r[1]) if v) for r in keep]
        out = []
        for i, r in enumerate(keep):
            if not any(sup[k] < sup[i] or (sup[k] == sup[i] and k < i) for k in range(len(keep)) if k != i):
                out.append(r)
        rows = out
    return [r[1] for r in rows]


def incidence(P, pre, post):
    T = list(pre)
    C = [[post[t].get(p, 0) - pre[t].get(p, 0) for t in T] for p in P]
    return T, C


# ---------------------------------------------------------------- siphons / trappes
def siphons(P, pre, post):
    T = list(pre)
    prod = {p: {t for t in T if post[t].get(p, 0) > 0} for p in P}   # •p
    cons = {p: {t for t in T if pre[t].get(p, 0) > 0} for p in P}    # p•
    sip, trp = [], []
    for r in range(1, len(P) + 1):
        for S in combinations(P, r):
            ins = set().union(*[prod[p] for p in S]); outs = set().union(*[cons[p] for p in S])
            if ins <= outs: sip.append(frozenset(S))      # •S ⊆ S•
            if outs <= ins: trp.append(frozenset(S))      # S• ⊆ •S
    mins = [s for s in sip if not any(o < s for o in sip)]
    return sip, mins, trp


def main():
    # ============ cas de base
    base = analyse(build("MT"), "CAS DE BASE (A2 : Mem puis Tool)")
    P, ix = base["P"], base["ix"]
    pre, post, inh, M0 = build("MT")[1:]
    check("marquages", len(base["dist"]), 101)
    check("arcs", len(base["arcs"]), 202)
    check("marquages sans successeur", len(base["dead"]), 10)
    check("terminaisons correctes", len(base["good"]), 5)
    check("blocages", len(base["bad"]), 5)
    check("profondeur maximale", max(base["dist"].values()), 16)
    check("borne globale", max(max(M) for M in base["dist"]), 3)
    bounds = {p: max(M[ix[p]] for M in base["dist"]) for p in P}
    check("places de borne 3", sorted(p for p, b in bounds.items() if b == 3), sorted(["Q", "Res", "Done", "Fail"]))
    check("autres places de borne 1", sorted(p for p, b in bounds.items() if b == 1), sorted(set(P) - {"Q", "Res", "Done", "Fail"}))
    check("distance min vers un blocage", min(base["dist"][M] for M in base["bad"]), 2)
    check("distances des 5 blocages", sorted(base["dist"][M] for M in base["bad"]), [2, 6, 6, 10, 10])
    term = sorted((M[ix["Done"]], M[ix["Fail"]], M[ix["Bud"]]) for M in base["good"])
    check("terminaisons (Done, Fail, Bud)", term, [(0, 3, 0), (1, 2, 0), (2, 1, 0), (3, 0, 0), (3, 0, 1)])
    check("blocages : tous A1_Tool=A2_x=1", all(M[ix["A1_Tool"]] == 1 and M[ix["A2_x"]] == 1 for M in base["bad"]), True)
    check("marquages coaccessibles (sûrs)", len(base["co"]), 94)
    check("marquages avec M(A1_Tool)+M(A2_x)<=1", sum(1 for M in base["dist"] if M[ix["A1_Tool"]] + M[ix["A2_x"]] <= 1), 94)
    check("marquages avec A1_Tool=A2_x=1", sum(1 for M in base["dist"] if M[ix["A1_Tool"]] == 1 and M[ix["A2_x"]] == 1), 7)
    deg = Counter(len(base["succ"][M]) for M in base["dist"])
    check("distribution des degrés sortants", sorted(deg.items()), [(0, 10), (1, 26), (2, 30), (3, 24), (4, 11)])
    combo = Counter(("idle" if M[ix["A1_idle"]] else "Tool" if M[ix["A1_Tool"]] else "TM",
                     "idle" if M[ix["A2_idle"]] else "x" if M[ix["A2_x"]] else "xy") for M in base["dist"])
    check("répartition par situation des agents", sorted(combo.values()), [7, 16, 16, 16, 16, 30])
    from math import comb
    f = lambda m: comb(m + 2, 2) + comb(m + 3, 3)
    check("décompte à la main 30+4x16+7", f(3) + 4 * f(2) + f(1), 101)

    # P-semi-flots
    T, C = incidence(P, pre, post)
    fl = farkas(C, len(P), len(T))
    supports = sorted(tuple(sorted(P[i] for i, v in enumerate(y) if v)) for y in fl)
    exp = sorted([("A2_idle", "A2_x", "A2_xy"), ("A1_idle", "A1_Tool", "A1_TM"), ("A1_TM", "A2_x", "A2_xy", "Mem"),
                  ("A1_Tool", "A1_TM", "A2_xy", "Tool"),
                  ("A1_Tool", "A1_TM", "A2_x", "A2_xy", "Done", "Fail", "Q", "Res")])
    check("P-semi-flots minimaux (supports)", supports, sorted(tuple(sorted(s)) for s in exp))
    vals = sorted(sum(y[i] * base["m0"][i] for i in range(len(P))) for y in fl)
    check("valeurs f^T M0", vals, [1, 1, 1, 1, 3])
    inv_ok = all(sum(y[i] * M[i] for i in range(len(P))) == sum(y[i] * base["m0"][i] for i in range(len(P)))
                 for y in fl for M in base["dist"])
    check("invariants conservés sur les 101 marquages", inv_ok, True)
    check("places non couvertes", sorted(P[i] for i in range(len(P)) if not any(y[i] for y in fl)), ["Bud"])

    # siphons
    sip, mins, trp = siphons(P, pre, post)
    check("sous-ensembles testés", 2 ** len(P) - 1, 8191)
    check("siphons", len(sip), 631)
    check("siphons minimaux", len(mins), 7)
    Sstar = frozenset(["A1_TM", "A2_xy", "Tool", "Mem"])
    check("S* est un siphon minimal", Sstar in mins, True)
    check("M0(S*)", sum(M0[p] for p in Sstar), 2)
    check("trappes non vides contenues dans S*", sum(1 for t in trp if t <= Sstar), 0)
    empty_in = {tuple(sorted(s)): sum(1 for M in base["bad"] if all(M[ix[p]] == 0 for p in s)) for s in mins}
    print("siphons minimaux vidés dans combien de blocages :")
    for s, n in empty_in.items(): print("   ", s, n, "/ 5")
    check("S* vide dans les 5 blocages", empty_in[tuple(sorted(Sstar))], 5)
    check("siphons minimaux vidés dans au moins un blocage", sorted(s for s, n in empty_in.items() if n), sorted([("Bud",), tuple(sorted(Sstar))]))
    check("S1={Bud} vide dans 3 blocages", empty_in[("Bud",)], 3)

    # ============ supervision (base)
    sup = analyse(build("MT", monitor=True), "CAS DE BASE SUPERVISÉ")
    check("supervisé : marquages", len(sup["dist"]), 94)
    check("supervisé : arcs", len(sup["arcs"]), 184)
    check("supervisé : terminaisons correctes", len(sup["good"]), 5)
    check("supervisé : blocages", len(sup["bad"]), 0)
    check("supervisé : places", len(sup["P"]), 14)
    proj = {M[:-1] for M in sup["dist"]}
    check("supervisé : projection ⊆ marquages initiaux et = marquages sûrs", proj, base["co"])
    # ℓ^T C
    ell = [1 if p in ("A1_Tool", "A2_x") else 0 for p in P]
    lc = [sum(ell[i] * C[i][j] for i in range(len(P))) for j in range(len(T))]
    check("ℓ^T C sur (a1_tool,a1_mem,a1_fin,a2_1,a2_2,a2_fin,v_acc,v_retry,v_aband)", lc, [1, -1, 0, 1, -1, 0, 0, 0, 0])
    check("admissibilité : ℓ^T C <= 0 sur Tu", all(lc[T.index(t)] <= 0 for t in T if t not in ("a1_tool", "a2_1")), True)

    # ============ variante
    var = analyse(build("TM"), "VARIANTE (A2 : Tool puis Mem)")
    Pv = var["P"]; ixv = var["ix"]; prev, postv, inhv, M0v = build("TM")[1:]
    check("variante : marquages", len(var["dist"]), 94)
    check("variante : arcs", len(var["arcs"]), 184)
    check("variante : sans successeur", len(var["dead"]), 5)
    check("variante : blocages", len(var["bad"]), 0)
    check("variante : borne", max(max(M) for M in var["dist"]), 3)
    Tv, Cv = incidence(Pv, prev, postv)
    flv = farkas(Cv, len(Pv), len(Tv))
    supv = sorted(tuple(sorted(Pv[i] for i, v in enumerate(y) if v)) for y in flv)
    check("variante : nombre de P-semi-flots", len(flv), 5)
    check("variante : f Tool = A1_Tool + A1_TM + A2_x + A2_xy + Tool",
          tuple(sorted(["A1_Tool", "A1_TM", "A2_x", "A2_xy", "Tool"])) in supv, True)
    check("variante : f Mem = A1_TM + A2_xy + Mem", tuple(sorted(["A1_TM", "A2_xy", "Mem"])) in supv, True)
    sipv, minsv, trpv = siphons(Pv, prev, postv)
    check("variante : siphons minimaux", len(minsv), 6)
    Sres = frozenset(["A1_TM", "A2_xy", "Tool", "Mem"])
    check("variante : siphon des ressources est un siphon", Sres in sipv, True)
    check("variante : siphon des ressources minimal ?", Sres in minsv, False)
    check("variante : trappes non vides dans le siphon des ressources", sum(1 for t in trpv if t <= Sres) >= 1, True)
    mn = min(sum(M[ixv[p]] for p in Sres) for M in var["dist"])
    check("variante : min de jetons dans le siphon des ressources", mn, 1)
    supv2 = analyse(build("TM", monitor=True), "VARIANTE + MONITEUR (M(A1_Tool)+M(A2_Tool)<=1)")
    check("variante supervisée : marquages / arcs", (len(supv2["dist"]), len(supv2["arcs"])), (94, 184))
    check("variante supervisée : blocages", len(supv2["bad"]), 0)
    check("variante : moniteur redondant (même ensemble de marquages)", {M[:-1] for M in supv2["dist"]} == set(var["dist"]), True)

    # ============ T4
    d = (3, 4, 6)
    lam = lambda k: max(max(d), sum(d) / k)
    check("λ(1), λ(2), λ(3), λ(6)", [lam(1), lam(2), lam(3), lam(6)], [13.0, 6.5, 6.0, 6.0])
    kmin = next(k for k in range(1, 20) if sum(d) / k <= max(d))
    check("nombre minimal de jetons saturant le débit", kmin, 3)
    k = 2; t1, t2, t3 = [], [], []
    for n in range(6):
        t1.append(max(t1[n - 1] + d[0] if n else 0, t3[n - k] + d[2] if n >= k else 0))
        t2.append(max(t2[n - 1] + d[1] if n else 0, t1[n] + d[0]))
        t3.append(max(t3[n - 1] + d[2] if n else 0, t2[n] + d[1]))
    check("dates étape 1 (k=2)", t1, [0, 3, 13, 19, 26, 32])
    check("dates étape 2 (k=2)", t2, [3, 7, 16, 22, 29, 35])
    check("dates étape 3 (k=2)", t3, [7, 13, 20, 26, 33, 39])

    print("\nRÉSULTAT :", sum(RESULTS), "vérifications correctes sur", len(RESULTS))
    if not all(RESULTS): raise SystemExit("au moins une vérification est FAUSSE")


if __name__ == "__main__":
    main()
