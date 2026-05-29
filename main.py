from __future__ import annotations

"""
Conservation Spectral Analysis REST API
========================================
FastAPI server providing graph spectral analysis endpoints
for computing conservation ratios, spectral comparisons,
and anomaly detection across domains.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
import numpy as np
from scipy import linalg as la
from scipy.sparse.csgraph import laplacian
import itertools

app = FastAPI(
    title="Conservation Spectral Analysis API",
    version="1.0.0",
    description="REST API for graph spectral analysis of conservation ratios across domains.",
)

# ---------------------------------------------------------------------------
# Domain preset adjacency matrices (realistic exemplars)
# ---------------------------------------------------------------------------

DOMAIN_GRAPHS: dict[str, dict] = {}  # type: ignore[type-arg]


def _symmetric(a: np.ndarray) -> np.ndarray:
    """Make a matrix symmetric (undirected graph)."""
    return (a + a.T) / 2.0


def _init_domains():
    # --- Music (C major triad + extensions) ---
    music = np.array([
        [0, 1, 0, 1, 0, 0, 1],
        [1, 0, 1, 0, 1, 0, 0],
        [0, 1, 0, 1, 0, 1, 0],
        [1, 0, 1, 0, 0, 0, 1],
        [0, 1, 0, 0, 0, 1, 0],
        [0, 0, 1, 0, 1, 0, 1],
        [1, 0, 0, 1, 0, 1, 0],
    ], dtype=float)

    # --- Ecology (trophic web: 6 species) ---
    ecology = _symmetric(np.array([
        [0, 1, 0, 0, 0, 1],
        [0, 0, 1, 1, 0, 0],
        [0, 0, 0, 1, 1, 0],
        [0, 0, 0, 0, 1, 0],
        [0, 0, 0, 0, 0, 1],
        [0, 0, 0, 0, 0, 0],
    ], dtype=float))

    # --- Economics (sector coupling: 5 sectors) ---
    economics = _symmetric(np.array([
        [0, .8, .3, .2, .1],
        [0, 0, .6, .4, .2],
        [0, 0, 0, .7, .3],
        [0, 0, 0, 0, .5],
        [0, 0, 0, 0, 0],
    ], dtype=float))

    # --- Legal (precedent citation: 5 cases) ---
    legal = _symmetric(np.array([
        [0, 1, 0, 1, 0],
        [0, 0, 1, 0, 1],
        [0, 0, 0, 1, 0],
        [0, 0, 0, 0, 1],
        [0, 0, 0, 0, 0],
    ], dtype=float))

    # --- Neural (small-world: 8 nodes) ---
    neural = np.zeros((8, 8))
    for i in range(8):
        neural[i, (i + 1) % 8] = 1
        neural[(i + 1) % 8, i] = 1
        neural[i, (i + 2) % 8] = 0.5
        neural[(i + 2) % 8, i] = 0.5

    # --- Social (friendship: 6 people) ---
    social = _symmetric(np.array([
        [0, 1, 1, 0, 0, 0],
        [0, 0, 1, 1, 0, 0],
        [0, 0, 0, 1, 1, 0],
        [0, 0, 0, 0, 1, 1],
        [0, 0, 0, 0, 0, 1],
        [0, 0, 0, 0, 0, 0],
    ], dtype=float))

    # --- Supply chain (6 nodes) ---
    supply_chain = _symmetric(np.array([
        [0, .9, 0, 0, 0, .3],
        [0, 0, .8, 0, 0, 0],
        [0, 0, 0, .7, .4, 0],
        [0, 0, 0, 0, .6, 0],
        [0, 0, 0, 0, 0, .5],
        [0, 0, 0, 0, 0, 0],
    ], dtype=float))

    for name, mat in [
        ("music", music),
        ("ecology", ecology),
        ("economics", economics),
        ("legal", legal),
        ("neural", neural),
        ("social", social),
        ("supply-chain", supply_chain),
    ]:
        DOMAIN_GRAPHS[name] = {
            "adjacency": mat.tolist(),
            "nodes": mat.shape[0],
            "description": f"Preset graph for the {name} domain",
        }


_init_domains()


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _to_numpy(matrix: List[List[float]]) -> np.ndarray:
    a = np.array(matrix, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("Adjacency matrix must be square")
    if a.shape[0] < 2:
        raise ValueError("Matrix must be at least 2×2")
    return _symmetric(a)


def _spectral_analysis(A: np.ndarray) -> dict:
    """Full spectral analysis of an adjacency matrix."""
    n = A.shape[0]
    D = np.diag(A.sum(axis=1))
    L = D - A

    # Eigenvalues of the Laplacian (sorted ascending)
    eigvals = np.sort(np.real(la.eigvalsh(L)))
    eigenvalues = eigvals.tolist()

    # Spectral gap
    spectral_gap = float(eigvals[1] - eigvals[0])

    # Fiedler value & vector
    fiedler_value = float(eigvals[1])
    _, eigvecs = la.eigh(L)
    fiedler_vector = eigvecs[:, 1].tolist()

    # λ_max of adjacency
    adj_eigvals = np.sort(np.real(la.eigvalsh(A)))
    lambda_max = float(adj_eigvals[-1])

    # Conservation ratio: λ₂(L) / λ_max(A)
    conservation_ratio = fiedler_value / lambda_max if lambda_max != 0 else 0.0

    # Cheeger constant estimate: h ≈ λ₂(L) / 2
    cheeger_estimate = fiedler_value / 2.0

    # Node importance via eigenvector centrality (adjacency spectrum)
    # Use eigenvector of largest eigenvalue
    idx_max = np.argmax(adj_eigvals)
    centrality = np.abs(eigvecs[:, idx_max]) if idx_max < eigvecs.shape[1] else np.ones(n) / n
    # Fallback: degree-based if centrality is trivial
    if np.allclose(centrality, centrality[0]):
        centrality = A.sum(axis=1)
    if centrality.sum() > 0:
        centrality = centrality / centrality.sum()
    ranking = sorted(
        range(n), key=lambda i: centrality[i], reverse=True
    )

    return {
        "eigenvalues": eigenvalues,
        "conservation_ratio": conservation_ratio,
        "fiedler_value": fiedler_value,
        "fiedler_vector": fiedler_vector,
        "spectral_gap": spectral_gap,
        "lambda_max": lambda_max,
        "cheeger_constant_estimate": cheeger_estimate,
        "node_importance": {
            "ranking": ranking,
            "centrality_scores": centrality.tolist(),
        },
    }


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class MatrixInput(BaseModel):
    adjacency: List[List[float]] = Field(..., description="Square adjacency matrix (n×n)")


class CompareInput(BaseModel):
    adjacency_a: List[List[float]] = Field(..., description="First adjacency matrix")
    adjacency_b: List[List[float]] = Field(..., description="Second adjacency matrix")


class TimeSeriesInput(BaseModel):
    matrices: List[List[List[float]]] = Field(..., description="Time-ordered list of adjacency matrices")
    threshold_sigma: float = Field(2.0, description="Anomaly threshold in standard deviations")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok", "service": "conservation-spectral-api"}


@app.get("/domains/{domain}")
def get_domain(domain: str):
    if domain not in DOMAIN_GRAPHS:
        valid = list(DOMAIN_GRAPHS.keys())
        raise HTTPException(404, f"Unknown domain '{domain}'. Available: {valid}")
    return DOMAIN_GRAPHS[domain]


@app.post("/analyze")
def analyze(req: MatrixInput):
    try:
        A = _to_numpy(req.adjacency)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _spectral_analysis(A)


@app.post("/compare")
def compare(req: CompareInput):
    try:
        A = _to_numpy(req.adjacency_a)
        B = _to_numpy(req.adjacency_b)
    except ValueError as e:
        raise HTTPException(400, str(e))

    result_a = _spectral_analysis(A)
    result_b = _spectral_analysis(B)

    # Alignment coefficient α: 1 - ||A/||A|| - B/||B||||
    a_flat = A.flatten()
    b_flat = B.flatten()
    na = np.linalg.norm(a_flat)
    nb = np.linalg.norm(b_flat)
    if na > 0 and nb > 0:
        alignment = 1.0 - float(np.linalg.norm(a_flat / na - b_flat / nb))
    else:
        alignment = 0.0

    # Cosine similarity of eigenvalue spectra
    ev_a = np.array(result_a["eigenvalues"])
    ev_b = np.array(result_b["eigenvalues"])
    min_len = min(len(ev_a), len(ev_b))
    ev_a_padded = np.zeros(max(len(ev_a), len(ev_b)))
    ev_b_padded = np.zeros(max(len(ev_a), len(ev_b)))
    ev_a_padded[:len(ev_a)] = ev_a
    ev_b_padded[:len(ev_b)] = ev_b
    dot = float(np.dot(ev_a_padded, ev_b_padded))
    norms = float(np.linalg.norm(ev_a_padded) * np.linalg.norm(ev_b_padded))
    cosine_sim = dot / norms if norms > 0 else 0.0

    # Fiedler partition comparison
    fv_a = np.array(result_a["fiedler_vector"])
    fv_b = np.array(result_b["fiedler_vector"])
    min_n = min(len(fv_a), len(fv_b))
    partition_a = (fv_a[:min_n] >= 0).astype(int).tolist()
    partition_b = (fv_b[:min_n] >= 0).astype(int).tolist()
    agreement = sum(1 for a, b in zip(partition_a, partition_b) if a == b) / min_n if min_n > 0 else 0.0

    return {
        "alignment_coefficient": alignment,
        "eigenvalue_cosine_similarity": cosine_sim,
        "fiedler_partition_comparison": {
            "partition_a": partition_a,
            "partition_b": partition_b,
            "agreement_fraction": agreement,
        },
        "conservation_ratio_a": result_a["conservation_ratio"],
        "conservation_ratio_b": result_b["conservation_ratio"],
    }


@app.post("/detect-anomaly")
def detect_anomaly(req: TimeSeriesInput):
    if len(req.matrices) < 2:
        raise HTTPException(400, "Need at least 2 matrices for anomaly detection")

    cr_series = []
    for i, mat in enumerate(req.matrices):
        try:
            A = _to_numpy(mat)
        except ValueError as e:
            raise HTTPException(400, f"Matrix at index {i}: {e}")
        cr = _spectral_analysis(A)["conservation_ratio"]
        cr_series.append({"timestep": i, "conservation_ratio": cr})

    ratios = [entry["conservation_ratio"] for entry in cr_series]
    mean_cr = float(np.mean(ratios))
    std_cr = float(np.std(ratios))

    # Anomaly detection: CR drops significantly
    anomalies = []
    for i, r in enumerate(ratios):
        if std_cr > 0 and (r - mean_cr) < -req.threshold_sigma * std_cr:
            anomalies.append({"timestep": i, "conservation_ratio": r, "deviation": float(r - mean_cr)})

    # Change-point detection: significant absolute change
    change_points = []
    for i in range(1, len(ratios)):
        delta = ratios[i] - ratios[i - 1]
        if std_cr > 0 and abs(delta) > req.threshold_sigma * std_cr:
            change_points.append({
                "from_timestep": i - 1,
                "to_timestep": i,
                "delta": float(delta),
                "from_cr": ratios[i - 1],
                "to_cr": ratios[i],
            })

    return {
        "conservation_ratio_series": cr_series,
        "statistics": {
            "mean": mean_cr,
            "std": std_cr,
            "min": float(np.min(ratios)),
            "max": float(np.max(ratios)),
        },
        "anomalies": anomalies,
        "change_points": change_points,
        "threshold_sigma": req.threshold_sigma,
    }
