"""Fast strongest reduced costs (C++ engine with warm-started maximum flows).

Same output as :func:`macroitems.dual.best_reduced_costs`, computed exactly on
integer data by the C++ library ``macroitems/cpp/rc_engine.cpp``:

* the values ``b_i = p_i - lambda_h w_i`` are scaled to integers by the
  denominator of ``lambda_h = p(H)/w(H)``;
* on the null region ``Z`` the closure arcs are used as they are, with values
  ``b``; on the full region ``F`` the arcs are reversed and the values are
  ``-b``, since co-closed sets of ``F`` are closed sets of the reverse graph;
* engine ``"warm"`` computes the base maximum flow once. For every item it
  pushes only the extra flow from the item to the sink in the residual network,
  and then undoes the arcs it touched; ``"tree"`` also keeps the flow of a
  prerequisite while its descendants are processed.

Numerics.  All the integer arithmetic on the Python side is done with Python
integers: the data are converted item by item (exact for integral floats), the
sums ``p(H)``, ``w(H)`` and the products ``W p_i - P w_i`` are exact, and the
results of the engine are rescaled as Python integers before the single final
division.  The engine works in 64-bit integers; it is called only when the sum
of the absolute scaled values is below ``2**61`` (otherwise ``OverflowError``,
or ``None`` for :func:`fast_tight_sets`), which bounds every flow and every
residual capacity it forms.

Build.  The library is compiled on first use with ``g++ -O3`` into a cache
directory named after the hash of the source and of the flags (default
``~/.cache/macroitems``; set ``MACROITEMS_CPP`` to choose another), so it works
for editable and non-editable installs alike.  Concurrent first uses are safe:
the build runs under a file lock and the shared object is written to a
temporary name and renamed atomically.  ``MACROITEMS_CPP_FLAGS`` replaces the
optimisation flags (used by the sanitizer job of the CI).
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
import tempfile
import time
from math import gcd
from typing import Optional

import numpy as np

from .instance import Instance
from .path import LPSolution

__all__ = ["fast_reduced_costs", "fast_tight_sets", "ENGINES"]

# "goldberg" needs third_party/flow_s.c next to the source, which is not
# distributed; without it the engine returns an error (RuntimeError here).
ENGINES = {"cold": 0, "warm": 1, "goldberg": 2, "sap": 3, "tree": 4}
_SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpp")
_LIB = None
_LIMIT = 2 ** 61


def _build_dir(key: str) -> str:
    base = os.environ.get("MACROITEMS_CPP") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "macroitems")
    return os.path.join(base, f"rc-{key}")


def _compile(src: str, gold: Optional[str], flags: list, so: str) -> None:
    """Compile into a temporary file in the target directory, then rename it
    atomically: a concurrent reader sees either no file or a complete one."""
    d = os.path.dirname(so)
    objs, tmp_files = [], []
    try:
        if gold:
            fd, obj = tempfile.mkstemp(suffix=".o", dir=d)
            os.close(fd)
            tmp_files.append(obj)
            subprocess.run(["gcc", "-std=gnu17", "-w", *flags, "-c", gold, "-o", obj], check=True)
            objs.append(obj)
        fd, tmp = tempfile.mkstemp(suffix=".so", dir=d)
        os.close(fd)
        tmp_files.append(tmp)
        cmd = ["g++", "-std=c++17", *flags, "-shared"] + (["-DWITH_GOLDBERG"] if gold else []) + [src, *objs, "-o", tmp]
        subprocess.run(cmd, check=True)
        os.replace(tmp, so)
        tmp_files.remove(tmp)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"building the C++ engine failed: {exc}") from exc
    finally:
        for f in tmp_files:
            try:
                os.remove(f)
            except OSError:
                pass


def _library():
    global _LIB
    if _LIB is not None:
        return _LIB
    src = os.path.join(_SRC_DIR, "rc_engine.cpp")
    if not os.path.exists(src):
        raise FileNotFoundError(f"C++ engine source not found: {src}")
    gold = os.path.join(_SRC_DIR, "third_party", "flow_s.c")
    gold = gold if os.path.exists(gold) else None
    flags = (os.environ.get("MACROITEMS_CPP_FLAGS") or "-O3 -march=native").split() + ["-fPIC"]
    h = hashlib.sha256()
    for f in [src] + ([gold] if gold else []):
        with open(f, "rb") as fh:
            h.update(fh.read())
    h.update(" ".join(flags).encode())
    build = _build_dir(h.hexdigest()[:16])
    os.makedirs(build, exist_ok=True)
    so = os.path.join(build, "librc.so")
    if not os.path.exists(so):
        lock = open(os.path.join(build, ".lock"), "w")
        try:
            try:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            except ImportError:          # no fcntl (Windows): the atomic rename still applies
                pass
            if not os.path.exists(so):   # another process may have built it meanwhile
                _compile(src, gold, flags, so)
        finally:
            lock.close()
    lib = ctypes.CDLL(so)
    lib.rc_region.restype = ctypes.c_int
    lib.rc_region.argtypes = [ctypes.c_int, ctypes.c_int,
                              np.ctypeslib.ndpointer(np.int32), np.ctypeslib.ndpointer(np.int32),
                              np.ctypeslib.ndpointer(np.int64), np.ctypeslib.ndpointer(np.int64),
                              ctypes.c_int, np.ctypeslib.ndpointer(np.float64)]
    lib.rc_tree128.restype = ctypes.c_int
    lib.rc_tree128.argtypes = [ctypes.c_int, ctypes.c_int,
                               np.ctypeslib.ndpointer(np.int32), np.ctypeslib.ndpointer(np.int32),
                               np.ctypeslib.ndpointer(np.int64), np.ctypeslib.ndpointer(np.uint64),
                               np.ctypeslib.ndpointer(np.int64), np.ctypeslib.ndpointer(np.uint64),
                               ctypes.c_longlong, ctypes.c_ulonglong, ctypes.c_int,
                               np.ctypeslib.ndpointer(np.uint8), np.ctypeslib.ndpointer(np.float64)]
    lib.tight_sets.restype = ctypes.c_int
    lib.tight_sets.argtypes = [ctypes.c_int, ctypes.c_int,
                               np.ctypeslib.ndpointer(np.int32), np.ctypeslib.ndpointer(np.int32),
                               np.ctypeslib.ndpointer(np.int64), np.ctypeslib.ndpointer(np.uint8),
                               np.ctypeslib.ndpointer(np.float64)]
    _LIB = lib
    return lib


def _exact_ints(values: np.ndarray) -> list:
    """Integral floats as exact Python integers (int() of a float is exact)."""
    out = [int(x) for x in values.tolist()]
    if any(out[k] != v for k, v in enumerate(values.tolist())):
        raise ValueError("data are not integral")
    return out


def _scaled_values(inst: Instance, H: np.ndarray):
    """Exact integer values b_i = (W p_i - P w_i) / G with lambda_h = P/W in lowest
    terms and G the gcd of all of them; returns (b, W, G, scale)."""
    scale = 1
    if not inst.is_integral():
        inst, scale = inst.scaled_to_integers()   # same factor on p and w: lambda_h is unchanged
        if not inst.is_integral():
            raise ValueError("the data do not scale exactly to integers")
    p, w = _exact_ints(inst.p), _exact_ints(inst.w)
    idx = np.flatnonzero(H).tolist()
    P, W = sum(p[i] for i in idx), sum(w[i] for i in idx)
    if W <= 0:
        raise ValueError("the split macroitem is empty or has no weight (degenerate capacity)")
    g = gcd(abs(P), W) or 1
    P, W = P // g, W // g                       # lambda_h = P / W, in lowest terms
    b = [W * pi - P * wi for pi, wi in zip(p, w)]
    G = 0
    for x in b:
        G = gcd(G, abs(x))
    G = G or 1
    return [x // G for x in b], W, G, scale


def _region(inst: Instance, mask: np.ndarray, values: list, reverse: bool, engine: int):
    nodes = np.flatnonzero(mask)
    pos = -np.ones(inst.n, dtype=np.int64)
    pos[nodes] = np.arange(nodes.size)
    a = inst.arcs
    keep = mask[a[:, 0]] & mask[a[:, 1]] if inst.m else np.zeros(0, bool)
    u, v = pos[a[keep, 0]], pos[a[keep, 1]]
    if reverse:
        u, v = v, u
    val = np.array([values[i] for i in nodes], dtype=np.int64)
    out = np.zeros(nodes.size, dtype=np.int64)
    stats = np.zeros(6)
    rc = _library().rc_region(int(nodes.size), int(u.size), u.astype(np.int32), v.astype(np.int32),
                              val, out, engine, stats)
    if rc != 0:
        raise RuntimeError(f"rc_region failed with code {rc}")
    return nodes, out, stats


def fast_reduced_costs(inst: Instance, sol: LPSolution, engine: str = "warm",
                       return_stats: bool = False):
    """Strongest reduced costs s*_i on Z and mu*_i on F (0 on H, nan elsewhere).

    Needs a nondegenerate capacity (a nonempty split macroitem H); raises
    ``ValueError`` otherwise, and ``OverflowError`` when the scaled values do
    not fit the 64-bit engine."""
    if sol.degenerate or not sol.H.any():
        raise ValueError("strongest reduced costs need a nondegenerate capacity (nonempty H)")
    b, W, G, scale = _scaled_values(inst, sol.H)
    if sum(abs(x) for x in b) >= _LIMIT:
        raise OverflowError("scaled values exceed the 64-bit range of the engine")
    out = np.full(inst.n, np.nan)
    out[sol.H] = 0.0
    stats = {}
    t0 = time.perf_counter()
    eng = ENGINES[engine]
    den = W * scale
    for name, mask, vals, rev in (("Z", sol.Z, b, False), ("F", sol.F, [-x for x in b], True)):
        if not mask.any():
            continue
        nodes, r, st = _region(inst, mask, vals, rev, eng)
        # r * G can exceed 2**63: rescale as Python integers, then one exact-rounded division
        out[nodes] = [int(x) * G / den for x in r.tolist()]
        stats[name] = st
    stats["seconds"] = time.perf_counter() - t0
    return (out, stats) if return_stats else out


def fast_tight_sets(inst: Instance, sol: LPSolution):
    """Smallest tight subset of H containing each item of H, via one maximum flow and the
    reachability of its residual network (C++).  Returns ``(nodes, Tm)`` with the same
    meaning as :func:`macroitems.faces.minimal_tight_sets`, or ``None`` when the data
    cannot be scaled to 64-bit integers (the caller then uses the reference method)."""
    if sol.degenerate or not sol.H.any():
        return None
    try:
        ball, W, G, scale = _scaled_values(inst, sol.H)
    except ValueError:
        return None
    nodes = np.flatnonzero(sol.H)
    k = nodes.size
    vals = [ball[i] for i in nodes.tolist()]
    if sum(abs(x) for x in vals) >= _LIMIT:     # checked on exact integers, before any int64 conversion
        return None
    b = np.array(vals, dtype=np.int64)
    pos = -np.ones(inst.n, dtype=np.int64)
    pos[nodes] = np.arange(k)
    a = inst.arcs
    keep = sol.H[a[:, 0]] & sol.H[a[:, 1]] if inst.m else np.zeros(0, bool)
    u, v = pos[a[keep, 0]].astype(np.int32), pos[a[keep, 1]].astype(np.int32)
    Tm = np.zeros((k, k), dtype=np.uint8)
    stats = np.zeros(2)
    rc = _library().tight_sets(int(k), int(u.size), u, v, b, Tm, stats)
    if rc != 0:
        return None
    return nodes, Tm.astype(bool)
