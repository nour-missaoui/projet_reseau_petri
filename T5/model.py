from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np


_BASE_PATH = Path(__file__).resolve().parents[1] / "T1" / "model.py"
_BASE_SPEC = spec_from_file_location("_t1_base_model", _BASE_PATH)
if _BASE_SPEC is None or _BASE_SPEC.loader is None:
    raise ImportError(f"Impossible de charger le modele T1 : {_BASE_PATH}")
_BASE = module_from_spec(_BASE_SPEC)
_BASE_SPEC.loader.exec_module(_BASE)

K = _BASE.K
R = _BASE.R

_RENOMMAGE_PLACES = {
    "A2_Mem": "A2_Tool",
    "A2_MT": "A2_TM",
}
P = [_RENOMMAGE_PLACES.get(p, p) for p in _BASE.P]

T = [
    "a1_tool",
    "a1_mem",
    "a1_fin",
    "a2_tool",
    "a2_mem",
    "a2_fin",
    "v_accept",
    "v_retry",
    "v_abandon",
]

pre = {t: dict(arcs) for t, arcs in _BASE.pre.items()}
post = {t: dict(arcs) for t, arcs in _BASE.post.items()}
inhib = {t: dict(arcs) for t, arcs in _BASE.inhib.items()}

# Dans T5, A2 prend Tool avant Mem, comme A1.
pre["a2_tool"] = {
    "Q": 1,
    "A2_idle": 1,
    "Tool": 1,
}
post["a2_tool"] = {"A2_Tool": 1}
pre["a2_mem"] = {
    "A2_Tool": 1,
    "Mem": 1,
}
post["a2_mem"] = {"A2_TM": 1}
pre["a2_fin"] = {"A2_TM": 1}

M0 = {
    _RENOMMAGE_PLACES.get(p, p): value
    for p, value in _BASE.M0.items()
}


def matrices():
    Pre = np.zeros((len(P), len(T)), dtype=int)
    Post = np.zeros((len(P), len(T)), dtype=int)

    for j, t in enumerate(T):
        for p, weight in pre[t].items():
            Pre[P.index(p), j] = weight
        for p, weight in post[t].items():
            Post[P.index(p), j] = weight

    return Pre, Post, Post - Pre


def enabled(M, t):
    if t not in T:
        raise ValueError(f"Transition inconnue : {t}")

    ordinary_arcs_enabled = all(
        M[p] >= weight for p, weight in pre[t].items()
    )
    inhibitor_arcs_enabled = all(
        M[p] < weight for p, weight in inhib.get(t, {}).items()
    )
    return ordinary_arcs_enabled and inhibitor_arcs_enabled


def fire(M, t):
    if not enabled(M, t):
        raise ValueError(f"Transition non sensibilisee : {t}")

    result = dict(M)
    for p, weight in pre[t].items():
        result[p] -= weight
    for p, weight in post[t].items():
        result[p] += weight
    return result
