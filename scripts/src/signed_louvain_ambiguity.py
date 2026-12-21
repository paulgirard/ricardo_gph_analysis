"""
Signed-Louvain ambiguity analysis.

Reuses the SignedLouvain implementation (signed_louvain.community_detection)
and the Jacomy et al. (2025) ambiguity semantics:

    c_ij  = (1/n) * sum_k 1[community_k(i) == community_k(j)]        (co-membership)
    a_ij  = 4 * c_ij * (1 - c_ij)                                    (edge ambiguity)
    a_i   = (1/d_i) * sum_{j ~ i} a_ij                               (node ambiguity)

Refs:
    Pougue-Biyong & Lambiotte, SignedLouvain (arXiv:2407.19288)
    Jacomy et al., Cluster Ambiguity in Networks as Substantive Knowledge (2025)
"""

from __future__ import annotations

import statistics
from typing import FrozenSet, Hashable, Iterable, TypedDict

import networkx as nx
import numpy as np
import signed_louvain.community_detection as cd
from signed_louvain import util
from signed_louvain.community_detection import Status, check_random_state
from sklearn.metrics import normalized_mutual_info_score

NodeId = Hashable
Partition = dict[NodeId, int]


# --------------------------------------------------------------------------- #
# 1. Runs of Signed-Louvain at a fixed resolution, across seeds               #
# --------------------------------------------------------------------------- #


def _run_signed_louvain(
    posgraph: nx.Graph,
    neggraph: nx.Graph,
    resolution: float,
    seed: int,
    weight: str,
    k: int,
    masks: list[bool],
    pass_max: int = 40,
    consider_empty_community: bool = True,
) -> tuple[dict[NodeId, int], float]:
    """One SignedLouvain run -> (partition, m_externe at resolution 1)."""
    results = cd.best_partition(
        layers=[posgraph, neggraph],
        layer_weights=[1, -1],
        resolutions=[resolution, resolution],
        masks=masks,
        k=k,
        initial_membership=None,
        weight=weight,
        random_state=seed,
        pass_max=pass_max,
        consider_empty_community=consider_empty_community,
        silent=True,
    )
    partition:dict[NodeId, int] = results["partition"]

    # Re-evaluate the partition at gamma=1: the only comparable quality metric.
    status = Status(
        layers=[posgraph, neggraph],
        layer_weights=[1, -1],
        resolutions=[1, 1],
        masks=masks,
        k=k,
        consider_empty_community=consider_empty_community,
        random_state=check_random_state(seed),
        weight_label=weight,
    )
    status.init(part=partition)
    m_externe = status.modularity()
    return partition, m_externe


def _partition_stability(partitions: list[dict]) -> float:
    """
    Mean pairwise symmetric-adjacency NMI between partitions.
    Higher means partitions are more consistent across seeds.
    """
    
    nodes = sorted(partitions[0].keys())
    labels = [np.array([p[n] for n in nodes]) for p in partitions]
    scores = []
    for i in range(len(labels)):
        for j in range(i + 1, len(labels)):
            scores.append(normalized_mutual_info_score(labels[i], labels[j]))
    return statistics.mean(scores) if scores else float("nan")


# --------------------------------------------------------------------------- #
# 2. Resolution selection (argmax of mean m_externe, tie-break on stability)  #
# --------------------------------------------------------------------------- #

class ResolutionSummary(TypedDict):
    mean_m_ext: float
    std_m_ext: float
    se_m_ext: float
    mean_n_com: float

class ChosenResolution(TypedDict):
    resolution: float
    partition: dict[NodeId, int]
    all_partitions: list[dict[NodeId, int]]
    modularity: float
    summary: ResolutionSummary


def select_resolution(
    posgraph: nx.Graph,
    neggraph: nx.Graph,
    *,
    grid: Iterable[float],
    seeds: list[int],
    weight: str = "TIBI",
    k: int = 2,
    masks: list[bool] | None = None,
    pass_max: int = 40,
    consider_empty_community: bool = True,
    verbose: bool = True,
) -> ChosenResolution:
    """
    Iterate over (resolution, seed), keep the partition per run, and return
    a summary dict plus the runs needed downstream for ambiguity computation.

    Returns
    -------
    dict with keys:
        best_resolution: float
        summary: {res: {"mean_m_ext", "std_m_ext", "se_m_ext", "mean_n_com"}}
        runs: {res: {"partitions": [...], "m_ext": [...]}}
    """
    if masks is None:
        masks = [False, True]

    partitions = {}
    modularities = {}
    summary: dict[float, ResolutionSummary] = {}

    for res in grid:
        parts:list[Partition]= []
        mext = []
        for seed in seeds:
            partition, m = _run_signed_louvain(
                posgraph, neggraph, res, seed, weight, k, masks,
                pass_max, consider_empty_community,
            )
            parts.append(partition)
            mext.append(m)
        partitions[res] =  parts
        modularities[res] = mext
        summary[res] = {
            "mean_m_ext": statistics.mean(mext),
            "std_m_ext": statistics.stdev(mext) if len(mext) > 1 else 0.0,
            "se_m_ext": (statistics.stdev(mext) / len(mext) ** 0.5) if len(mext) > 1 else 0.0,
            "mean_n_com": statistics.mean(len(set(p.values())) for p in parts),
        }

    # Primary criterion: argmax of the mean of exterior modularity (resolution 1).
    best_res = max(summary, key=lambda r: summary[r]["mean_m_ext"])

    # Tie-break: if another resolution is within its confidence interval,
    # prefer the one with the most stable partitions across seeds.
    best_se = summary[best_res]["se_m_ext"]
    tied = [
        r for r in summary
        if r != best_res
        and abs(summary[r]["mean_m_ext"] - summary[best_res]["mean_m_ext"])
            <= 1.96 * best_se
    ]
    if tied:
        candidates = [best_res] + tied
        stab = {r: _partition_stability(partitions[r]) for r in candidates}
        best_res = max(candidates, key=lambda r: stab[r])
        if verbose:
            print(f"  tie-break on NMI stability: candidates={candidates} -> {best_res}")

    if verbose:
        for res in sorted(summary):
            s = summary[res]
            flag = "  <-- best" if res == best_res else ""
            print(f"  r={res:.2f}  mean m_ext={s['mean_m_ext']:.5f} "
                  f"±{1.96*s['se_m_ext']:.5f}  n_com≈{s['mean_n_com']:.1f}{flag}")
     # Best (max m_ext) partition as the one used to colour edges/nodes.
    best_idx = int(np.argmax(modularities[best_res]))
    
    return ChosenResolution({
        "resolution": best_res, 
        "partition": partitions[best_res][best_idx],
        "all_partitions": partitions[best_res],
        "modularity":modularities[best_res][best_idx],
        "summary": summary[best_res]
    })


# --------------------------------------------------------------------------- #
# 3. Ambiguity metrics (Jacomy et al. 2025)                                   #
# --------------------------------------------------------------------------- #

def _co_membership(partitions: list[dict], u, v) -> float:
    """c_ij = fraction of runs where u and v share a community."""
    n = len(partitions)
    same = sum(1 for p in partitions if p[u] == p[v])
    return same / n

class EdgeAmbiguity(TypedDict):
    co_membership: float
    bridge_ness: float
    ambiguity: float

def compute_edge_ambiguity(
    graph: nx.Graph,
    partitions: list[Partition],
) -> dict[FrozenSet, EdgeAmbiguity]:
    """
    Return per-edge scores. Keys are frozenset({u, v}) — undirected edge ids.

    We iterate on *all* edges, positive and negative: the signed reinterpretation
    (a negative edge ending up intra-community is a failure) is handled by the
    caller via the TIBI sign, not by skipping edges.
    """
    out:dict[FrozenSet, EdgeAmbiguity] = {}
    for u, v in graph.edges():
        c = _co_membership(partitions, u, v)
        out[frozenset((u, v))] = {
            "co_membership": c,
            "bridge_ness": 1.0 - c,
            "ambiguity": 4.0 * c * (1.0 - c),
        }
    return out

def compute_node_ambiguity(
    graph: nx.Graph,
    edge_scores: dict,
) -> dict[NodeId, float]:
    """Node ambiguity a_i = mean of incident edge ambiguities (unweighted mean)."""
    per_node = {n: [] for n in graph.nodes()}
    for (key, s) in edge_scores.items():
        u, v = tuple(key)
        per_node[u].append(s["ambiguity"])
        per_node[v].append(s["ambiguity"])
    return {n: (statistics.mean(vals) if vals else 0.0)
            for n, vals in per_node.items()}


# --------------------------------------------------------------------------- #
# 4. Top-level orchestrator                                                   #
# --------------------------------------------------------------------------- #

class SignedLouvainAmbiguityResult(TypedDict):
    resolution: float
    partition: dict[NodeId, int]      


def apply_signed_louvain_ambiguity(
    graph: nx.Graph,
    *,
    resolution_grid: list[float] = [d / 20 for d in range(0, 18)],
    n_seeds: int = 30,
    seed_offset: int = 0,
    weight: str = "TIBI",
    k: int = 2,
    masks: list[bool] | None = None,
    pass_max: int = 40,
    consider_empty_community: bool = True,
    verbose: bool = True,
) -> SignedLouvainAmbiguityResult:
    """
    Full pipeline: resolution sweep + seed sweep, resolution selection, then
    edge/node ambiguity computed on the partitions of the chosen resolution.

    Returns
    -------
    dict with:
        best_resolution: float
        partitions: list of dict(node -> community), one per seed (best resolution)
        best_partition: dict(node -> community) used for coloring (argmax m_ext)
        edge_scores: {frozenset({u,v}): {"co_membership", "bridge_ness", "ambiguity"}}
        node_scores: {node: {"mean_ambiguity"}}
        summary: per-resolution summary
    """
    if masks is None:
        masks = [False, True]

    posgraph, neggraph = util.build_subgraphs(graph, weight=weight)
    seeds = [int(s) + seed_offset for s in
             np.random.RandomState(seed_offset + 42).randint(0, 1_000_000, size=n_seeds)]

    if verbose:
        print(f"seeds: {n_seeds}, grid: {resolution_grid}")

    sel = select_resolution(
        posgraph, neggraph,
        grid=resolution_grid, seeds=seeds,
        weight=weight, k=k, masks=masks,
        pass_max=pass_max, consider_empty_community=consider_empty_community,
        verbose=verbose,
    )
    best_res = sel["resolution"]
    best_partition = sel["partition"]
    all_partitions = sel["all_partitions"]
    
    

    edge_scores = compute_edge_ambiguity(graph, all_partitions)
    node_ambiguity = compute_node_ambiguity(graph, edge_scores)

    # Annotate the graph (graph-level only here; CSV/gephi-lite export is up to caller)
    for u, v in graph.edges():
        s = edge_scores[frozenset((u, v))]
        graph[u][v]["coMembershipScore"] = s["co_membership"]
        graph[u][v]["bridgeNessEdgeScore"] = s["bridge_ness"]
        graph[u][v]["ambiguityScore"] = s["ambiguity"]
        # sourceCommunityId for colouring, as in the TS implementation
        graph[u][v]["sourceCommunityId"] = (
            best_partition[u] if s["co_membership"] > 0.5 else "bridge"
        )
    for n in graph.nodes():
        graph.nodes[n]["meanAmbiguityScore"] = node_ambiguity[n]
        graph.nodes[n]["blockLouvainTibi"] = best_partition[n]

    return {
        "resolution": best_res,
        "partition": best_partition,
    }