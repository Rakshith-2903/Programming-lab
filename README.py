"""
LINK PREDICTION LAB EXAM 3 - COMPLETE CHEAT SHEET: 100 Q&A IN PYTHON CODE

Every question is a function qNN_...(): the question is in the comment above it,
the answer is the code inside (with short comments).

INDEX
  Q01-Q08  A. Basics (graph, U-E, adjacency lists, cleaning input)
  Q09-Q15  B. Jaccard
  Q16-Q25  C. Katz (walks vs paths, complexity, matrix form)
  Q26-Q30  D. Python / code details
  Q31-Q50  E. Likely modifications (new scores, filters, BFS, precision@K ...)
  Q51-Q70  F. More modifications (weighted, per-node top-K, thresholds ...)
  Q71-Q100 G. Even more modifications (simple paths, diameter, heap top-K ...)

RUN:  python link_prediction_cheatsheet_100_qa.py   -> runs every demo once.
It uses contact-high-school-proj-graph.txt if it is in the same folder,
otherwise a small built-in 8-node sample graph.
"""

import os
import sys
import math
import time
import heapq
import random
from collections import defaultdict, deque

BETA = 0.1
MAX_LEN = 6
DATA_FILE = "contact-high-school-proj-graph.txt"

# =====================================================================
# 0. BASE SOLUTION (same as link_prediction.py)
# =====================================================================
def load_graph(path):
    adj = defaultdict(list)
    seen = set()
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) < 2:
                continue
            u, v = int(p[0]), int(p[1])          # weight p[2] ignored
            if u == v:
                continue                          # no self edges
            key = (min(u, v), max(u, v))
            if key in seen:
                continue                          # no duplicate edges
            seen.add(key)
            adj[u].append(v)
            adj[v].append(u)
    return adj


def jaccard_scores(adj, nodes):
    nbr = {x: set(adj[x]) for x in nodes}
    res = []
    for i in range(len(nodes)):
        u = nodes[i]
        for j in range(i + 1, len(nodes)):
            v = nodes[j]
            if v in nbr[u]:
                continue
            inter = len(nbr[u] & nbr[v])
            union = len(nbr[u] | nbr[v])
            res.append((inter / union if union else 0.0, u, v))
    return res


def katz_scores(adj, nodes, beta=BETA, max_len=MAX_LEN):
    nbr = {x: set(adj[x]) for x in nodes}
    res = []
    for s in nodes:
        score = defaultdict(float)
        count = {s: 1}
        for l in range(1, max_len + 1):
            nxt = defaultdict(int)
            for u, c in count.items():
                for w in adj[u]:
                    nxt[w] += c
            count = nxt
            if l >= 2:
                for t, c in count.items():
                    score[t] += (beta ** l) * c
        for t in nodes:
            if t > s and t not in nbr[s]:
                res.append((score.get(t, 0.0), s, t))
    return res


def rank(scored):
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    return scored


def write_top(filename, ranked, k, header):
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), "w") as f:
        f.write(header + "\n")
        for score, u, v in ranked[:k]:
            f.write(f"{u} {v} {score:.6f}\n")


# Generic helper: add ANY new score with a one-line formula  (used in Q33-Q36)
def score_all_nonedges(adj, nodes, fn):
    """fn(u, v, nbr) -> score. Returns [(score, u, v)] for all non-edges."""
    nbr = {x: set(adj[x]) for x in nodes}
    out = []
    for i, u in enumerate(nodes):
        for v in nodes[i + 1:]:
            if v not in nbr[u]:
                out.append((fn(u, v, nbr), u, v))
    return out



def load_weighted_graph(path):
    """Same as load_graph but ALSO keeps weights: wadj[u][v] = w."""
    wadj = defaultdict(dict)
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) < 2:
                continue
            u, v = int(p[0]), int(p[1])
            w = float(p[2]) if len(p) > 2 else 1.0
            if u != v:
                wadj[u][v] = w
                wadj[v][u] = w
    return wadj


def walk_counts_from(adj, s, max_len=MAX_LEN):
    """per_level[l][t] = number of walks of length l from s to t."""
    count = {s: 1}
    per_level = {}
    for l in range(1, max_len + 1):
        nxt = defaultdict(int)
        for u, c in count.items():
            for w in adj[u]:
                nxt[w] += c
        count = nxt
        per_level[l] = dict(count)
    return per_level


def bfs_all(adj, s):
    """BFS distances from s to every reachable node."""
    dist = {s: 0}
    q = deque([s])
    while q:
        u = q.popleft()
        for w in adj[u]:
            if w not in dist:
                dist[w] = dist[u] + 1
                q.append(w)
    return dist


# =====================================================================
# A. BASICS (Q1 - Q8)
# =====================================================================

# Q1. What is link prediction?
# A: ranking non-existent edges by a score; the highest ones are the most likely missing/future links.
def q01_link_prediction(adj, nodes, k=3):
    return rank(jaccard_scores(adj, nodes))[:k]       # top-k predicted links


# Q2. How many non-edges are there?  A: |V|(|V|-1)/2 - |E|   (327 nodes, 5818 edges -> 47483)
def q02_count_nonedges(adj, nodes):
    V = len(nodes)
    E = sum(len(adj[x]) for x in nodes) // 2
    return V * (V - 1) // 2 - E


# Q3. Why pairs with u < v?  A: undirected graph, (u,v) == (v,u); u<v counts each pair once.
def q03_pairs_once(nodes):
    return [(nodes[i], nodes[j]) for i in range(len(nodes)) for j in range(i + 1, len(nodes))]


# Q4. Why adjacency lists, not a matrix?  A: O(V+E) space vs O(V^2); graph is sparse.
def q04_space(adj, nodes):
    list_cells = sum(len(adj[x]) for x in nodes)      # = 2E entries
    matrix_cells = len(nodes) ** 2
    return list_cells, matrix_cells


# Q5. Why use sets for neighbours?  A: 'in', &, | are O(1) average per element (list 'in' is O(degree)).
def q05_sets(adj, u, v):
    a, b = set(adj[u]), set(adj[v])
    return a & b, a | b                                # common neighbours, union


# Q6. How are weights ignored?  A: only p[0], p[1] are read in load_graph; p[2] is never used.
def q06_weights_ignored(line="1 2 183"):
    p = line.split()
    return int(p[0]), int(p[1])                        # weight dropped


# Q7. How are self / duplicate edges avoided?
def q07_clean_edges(edge_list):
    seen, out = set(), []
    for u, v in edge_list:
        if u == v:
            continue                                   # self edge
        key = (min(u, v), max(u, v))
        if key in seen:
            continue                                   # duplicate
        seen.add(key)
        out.append(key)
    return out


# Q8. Why defaultdict(list)?  A: missing key auto-creates [] so adj[u].append(v) never fails.
def q08_defaultdict():
    d = defaultdict(list)
    d[5].append(7)
    return dict(d)


# =====================================================================
# B. JACCARD (Q9 - Q15)
# =====================================================================

# Q9. Formula?  A: JC(u,v) = |N(u) & N(v)| / |N(u) | N(v)|
def q09_jaccard_pair(adj, u, v):
    a, b = set(adj[u]), set(adj[v])
    union = len(a | b)
    return len(a & b) / union if union else 0.0


# Q10. Range?  A: 0..1 ; 0 when no common neighbours, 1 when neighbour sets are identical.
def q10_range(jc_list):
    return min(s for s, _, _ in jc_list), max(s for s, _, _ in jc_list)


# Q11. Union empty (both isolated)?  A: avoid division by zero -> return 0.0
def q11_zero_union():
    a, b = set(), set()
    return len(a & b) / len(a | b) if (a | b) else 0.0


# Q12. Complexity?  A: about O(V^2 * d): ~47k pairs, each set op costs ~degree.
def q12_pair_count(nodes):
    V = len(nodes)
    return V * (V - 1) // 2


# Q13. Why high JC => likely link?  A: triadic closure - sharing many friends -> likely to be friends.
def q13_common_friends(adj, u, v):
    return sorted(set(adj[u]) & set(adj[v]))


# Q14. Weakness?  A: only distance-2 info; ignores longer paths; many pairs tie at 0.
def q14_zero_count(jc_list):
    return sum(1 for s, _, _ in jc_list if s == 0)


# Q15. Tie handling?  A: sort key (-score, u, v) -> deterministic output.
def q15_tie_sort(items):
    return sorted(items, key=lambda x: (-x[0], x[1], x[2]))


# =====================================================================
# C. KATZ (Q16 - Q25)
# =====================================================================

# Q16. Formula?  A: KS(u,v) = sum_{l=2..6} beta^l * (#paths of length l from u to v), beta = 0.1
def q16_katz_formula(path_counts, beta=BETA):
    """path_counts = {2: n2, 3: n3, ...}"""
    return sum((beta ** l) * c for l, c in path_counts.items())


# Q17. Why start at l=2?  A: for a NON-edge, #paths of length 1 is 0, so l=1 adds nothing.
def q17_len1_is_zero(adj, u, v):
    return 1 if v in adj[u] else 0                     # 0 for non-edges


# Q18. Walks or simple paths?  A: this code counts WALKS (nodes may repeat) = standard Katz.
#      Simple paths up to length 6 are too slow in pure Python for 327 nodes.
def q18_walk_vs_path_note():
    return "walks of length exactly l (same as entries of A^l)"


# Q19. How does the counting work?  A: level-by-level expansion (BFS-like) from a source.
def q19_walk_counts_from(adj, s, max_len=MAX_LEN):
    count = {s: 1}
    per_level = {}
    for l in range(1, max_len + 1):
        nxt = defaultdict(int)
        for u, c in count.items():
            for w in adj[u]:
                nxt[w] += c                            # extend every walk by one edge
        count = nxt
        per_level[l] = dict(count)                     # per_level[l][t] = #walks s->t of length l
    return per_level


# Q20. Why is beta small?  A: beta^l shrinks with l, so short connections matter more.
def q20_beta_powers(beta=BETA):
    return {l: beta ** l for l in range(2, 7)}


# Q21. Complexity?  A: sources * levels * 2|E|  ~ 327 * 6 * 11636 ~ 20 million operations.
def q21_operations(adj, nodes, levels=MAX_LEN):
    return len(nodes) * levels * sum(len(adj[x]) for x in nodes)


# Q22. Why are Katz scores big (~90)?  A: avg degree ~35 -> walks grow like d^l;
#      terms ~ (0.1*35)^l = 3.5^l > 1. Expected, not a bug.
def q22_growth_factor(adj, nodes, beta=BETA):
    avg_deg = sum(len(adj[x]) for x in nodes) / len(nodes)
    return beta * avg_deg                              # > 1 means big scores


# Q23. Is Katz symmetric?  A: yes, KS(u,v) == KS(v,u) -> compute only u < v.
def q23_symmetric(adj, nodes, u, v):
    a = {(x, y): s for s, x, y in katz_scores(adj, nodes)}
    return a[(min(u, v), max(u, v))]


# Q24. Relation to matrix powers?  A: (A^l)[u][v] = #walks of length l; KS = sum beta^l * A^l[u][v].
def q24_matrix_power_katz(adj, nodes, beta=BETA, max_len=MAX_LEN):
    n = len(nodes)
    idx = {x: i for i, x in enumerate(nodes)}
    A = [[0] * n for _ in range(n)]
    for u in nodes:
        for w in adj[u]:
            A[idx[u]][idx[w]] = 1
    P = A
    S = [[0.0] * n for _ in range(n)]
    for l in range(2, max_len + 1):
        P = [[sum(P[i][k] * A[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
        for i in range(n):
            for j in range(n):
                S[i][j] += (beta ** l) * P[i][j]
    return S                                           # only use on SMALL graphs


# Q25. Katz vs Jaccard?  A: Jaccard = common neighbours only (distance 2, normalized);
#      Katz = all connections up to 6 hops, rewards many short paths.
def q25_compare_top(adj, nodes):
    return rank(jaccard_scores(adj, nodes))[0], rank(katz_scores(adj, nodes))[0]


# =====================================================================
# D. PYTHON / CODE DETAILS (Q26 - Q30)
# =====================================================================

# Q26. key=lambda x: (-x[0], x[1], x[2]) ?  A: x=(score,u,v); -score = descending; u,v ascending.
def q26_sort_key():
    data = [(0.5, 2, 3), (0.5, 1, 4), (0.9, 5, 6)]
    return sorted(data, key=lambda x: (-x[0], x[1], x[2]))


# Q27. os.path.dirname(os.path.abspath(__file__)) ?  A: folder of this script.
def q27_script_folder():
    return os.path.dirname(os.path.abspath(__file__))


# Q28. f"{score:.6f}" ?  A: f-string, 6 digits after the decimal point.
def q28_fstring(score=0.123456789):
    return f"{score:.6f}"


# Q29. if __name__ == "__main__": ?  A: runs main() only when executed directly, not on import.
def q29_main_guard():
    return __name__


# Q30. nodes = sorted(adj.keys()) ?  A: fixed order -> reproducible output and the u<v logic works.
def q30_sorted_nodes(adj):
    return sorted(adj.keys())


# =====================================================================
# E. LIKELY MODIFICATIONS (Q31 - Q50)
# =====================================================================

# Q31. Change beta?  A: edit BETA at the top, or pass it:
def q31_change_beta(adj, nodes, beta=0.05):
    return rank(katz_scores(adj, nodes, beta=beta))


# Q32. Path lengths 2..4 instead of 2..6?  A: pass max_len (or set MAX_LEN = 4).
def q32_change_max_len(adj, nodes, max_len=4):
    return rank(katz_scores(adj, nodes, max_len=max_len))


# Q33. Common Neighbours score.
def q33_common_neighbors(adj, nodes):
    return rank(score_all_nonedges(adj, nodes, lambda u, v, nbr: len(nbr[u] & nbr[v])))


# Q34. Adamic-Adar: each common neighbour z gives 1/log(degree(z)).
def q34_adamic_adar(adj, nodes):
    f = lambda u, v, nbr: sum(1 / math.log(len(nbr[z])) for z in nbr[u] & nbr[v])
    return rank(score_all_nonedges(adj, nodes, f))     # common neighbour has degree >= 2, log > 0


# Q35. Preferential Attachment: d(u) * d(v).
def q35_preferential_attachment(adj, nodes):
    return rank(score_all_nonedges(adj, nodes, lambda u, v, nbr: len(nbr[u]) * len(nbr[v])))


# Q36. Resource Allocation: sum of 1/degree(z) over common neighbours.
def q36_resource_allocation(adj, nodes):
    f = lambda u, v, nbr: sum(1 / len(nbr[z]) for z in nbr[u] & nbr[v])
    return rank(score_all_nonedges(adj, nodes, f))


# Q37. Top-5 highest degree nodes.
def q37_top_degree(adj, nodes, n=5):
    deg = {x: len(adj[x]) for x in nodes}
    return sorted(deg.items(), key=lambda p: -p[1])[:n]


# Q38. Top-K predictions only for ONE node x.
def q38_top_for_node(adj, nodes, x, k=5):
    ranked = rank(jaccard_scores(adj, nodes))
    return [r for r in ranked if r[1] == x or r[2] == x][:k]


# Q39. K from the command line instead of input():  python file.py 20
def q39_k_from_argv(default=10):
    return int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else default


# Q40. Bottom-K (least likely) edges.
def q40_bottom_k(adj, nodes, k=5):
    ranked = rank(jaccard_scores(adj, nodes))
    return ranked[-k:]


# Q41. Combine Jaccard + Katz (average of normalized scores).
def q41_combined(adj, nodes, k=5):
    jd = {(u, v): s for s, u, v in jaccard_scores(adj, nodes)}
    kd = {(u, v): s for s, u, v in katz_scores(adj, nodes)}
    mj, mk = max(jd.values()) or 1, max(kd.values()) or 1
    combo = [((jd[p] / mj + kd[p] / mk) / 2, p[0], p[1]) for p in jd]
    return rank(combo)[:k]


# Q42. Count SIMPLE paths (no repeated node) of length exactly l between s and t.
def q42_count_simple_paths(adj, s, t, l):
    def dfs(u, depth, visited):
        if depth == l:
            return 1 if u == t else 0
        total = 0
        for w in adj[u]:
            if w not in visited:
                visited.add(w)
                total += dfs(w, depth + 1, visited)
                visited.remove(w)
        return total
    return dfs(s, 0, {s})                              # slow for all pairs; fine for one pair


# Q43. Shortest path length between two nodes (BFS).
def q43_bfs_distance(adj, s, t):
    dist = {s: 0}
    q = deque([s])
    while q:
        u = q.popleft()
        if u == t:
            return dist[u]
        for w in adj[u]:
            if w not in dist:
                dist[w] = dist[u] + 1
                q.append(w)
    return -1                                          # not connected


# Q44. Remove zero-score pairs from the output.
def q44_remove_zero(ranked):
    return [r for r in ranked if r[0] > 0]


# Q45. Number of connected components.
def q45_components(adj, nodes):
    seen, count = set(), 0
    for s in nodes:
        if s in seen:
            continue
        count += 1
        stack = [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            for w in adj[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
    return count


# Q46. Average degree and density.
def q46_avg_degree_density(adj, nodes):
    E = sum(len(adj[x]) for x in nodes) // 2
    V = len(nodes)
    return 2 * E / V, 2 * E / (V * (V - 1))


# Q47. Clustering coefficient of node x.
def q47_clustering(adj, x):
    nb = set(adj[x])
    d = len(nb)
    if d < 2:
        return 0.0
    links = sum(1 for u in nb for w in adj[u] if w in nb) // 2
    return links / (d * (d - 1) / 2)


# Q48. Normalize Katz scores to 0..1.
def q48_normalize(ranked):
    mx = ranked[0][0] or 1                             # ranked is sorted, first = max
    return [(s / mx, u, v) for s, u, v in ranked]


# Q49. Accuracy: hide 10% of edges, check how many appear in the top K (precision@K).
def q49_precision_at_k(adj, nodes, k=10):
    adj = {x: list(adj[x]) for x in nodes}             # work on a COPY
    edges = [(u, v) for u in adj for v in adj[u] if u < v]
    random.shuffle(edges)
    hidden = set(edges[:max(1, len(edges) // 10)])
    for u, v in hidden:
        adj[u].remove(v)
        adj[v].remove(u)
    top = rank(jaccard_scores(adj, nodes))[:k]
    hits = sum(1 for s, u, v in top if (u, v) in hidden)
    return hits / k


# Q50. Change the output file format (CSV) / write both rankings in ONE file.
def q50_write_one_file(jc, ks, k, filename="Both.csv"):
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), "w") as f:
        f.write("measure,node1,node2,score\n")
        for s, u, v in jc[:k]:
            f.write(f"Jaccard,{u},{v},{s:.4f}\n")
        for s, u, v in ks[:k]:
            f.write(f"Katz,{u},{v},{s:.4f}\n")
    return filename


# =====================================================================
# F. MORE MODIFICATIONS (Q51 - Q70)
# =====================================================================

# Q51. Use the edge WEIGHTS: weighted Jaccard = sum(min w) / sum(max w) over all neighbours.
def q51_weighted_jaccard(wadj, nodes):
    out = []
    for i, u in enumerate(nodes):
        for v in nodes[i + 1:]:
            if v in wadj[u]:
                continue                                       # existing edge
            keys = set(wadj[u]) | set(wadj[v])
            num = sum(min(wadj[u].get(z, 0), wadj[v].get(z, 0)) for z in keys)
            den = sum(max(wadj[u].get(z, 0), wadj[v].get(z, 0)) for z in keys)
            out.append((num / den if den else 0.0, u, v))
    return rank(out)


# Q52. Sorensen index: 2*|common| / (d(u) + d(v)).
def q52_sorensen(adj, nodes):
    f = lambda u, v, nbr: 2 * len(nbr[u] & nbr[v]) / (len(nbr[u]) + len(nbr[v]))
    return rank(score_all_nonedges(adj, nodes, f))


# Q53. Salton (cosine) index: |common| / sqrt(d(u) * d(v)).
def q53_salton(adj, nodes):
    f = lambda u, v, nbr: len(nbr[u] & nbr[v]) / ((len(nbr[u]) * len(nbr[v])) ** 0.5)
    return rank(score_all_nonedges(adj, nodes, f))


# Q54. Hub Promoted Index: |common| / min(d(u), d(v)).   (Hub Depressed = max instead of min)
def q54_hub_promoted(adj, nodes):
    f = lambda u, v, nbr: len(nbr[u] & nbr[v]) / min(len(nbr[u]), len(nbr[v]))
    return rank(score_all_nonedges(adj, nodes, f))


# Q55. Local Path index: |common neighbours| + eps * (#paths of length 3).  eps = 0.01
def q55_local_path(adj, nodes, eps=0.01):
    nbr = {x: set(adj[x]) for x in nodes}
    out = []
    for s in nodes:
        lv = walk_counts_from(adj, s, 3)
        for t in nodes:
            if t > s and t not in nbr[s]:
                out.append((lv[2].get(t, 0) + eps * lv[3].get(t, 0), s, t))
    return rank(out)


# Q56. Top-K predictions for EVERY node (each node's own best K partners).
def q56_top_k_per_node(ranked, k=3):
    best = defaultdict(list)
    for score, u, v in ranked:                                 # ranked is already sorted
        if len(best[u]) < k:
            best[u].append((v, score))
        if len(best[v]) < k:
            best[v].append((u, score))
    return best


# Q57. Predict only among nodes whose degree >= d_min.
def q57_degree_filter(adj, nodes, d_min=10):
    keep = [x for x in nodes if len(adj[x]) >= d_min]
    return rank(jaccard_scores(adj, keep)), len(keep)          # neighbour lists are still the full ones


# Q58. Speed-up: candidates only at distance 2 (share at least one common neighbour).
def q58_distance2_candidates(adj, nodes):
    nbr = {x: set(adj[x]) for x in nodes}
    cand = set()
    for z in nodes:                                            # every pair of neighbours of z
        ns = sorted(nbr[z])
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                if ns[j] not in nbr[ns[i]]:
                    cand.add((ns[i], ns[j]))
    out = [(len(nbr[u] & nbr[v]) / len(nbr[u] | nbr[v]), u, v) for u, v in cand]
    return rank(out)                                           # same top results, fewer pairs


# Q59. Find the WEAKEST existing edges (lowest Jaccard) = "suspicious" links.
def q59_weakest_existing_edges(adj, nodes, k=5):
    nbr = {x: set(adj[x]) for x in nodes}
    out = []
    for u in nodes:
        for v in adj[u]:
            if u < v:
                out.append((len(nbr[u] & nbr[v]) / len(nbr[u] | nbr[v]), u, v))
    out.sort(key=lambda x: (x[0], x[1], x[2]))                 # ascending
    return out[:k]


# Q60. Which edges are in BOTH the Jaccard top-K and the Katz top-K?
def q60_overlap(jc, ks, k=50):
    a = {(u, v) for _, u, v in jc[:k]}
    b = {(u, v) for _, u, v in ks[:k]}
    return sorted(a & b)


# Q61. Add a RANK column to the output file.
def q61_write_with_rank(ranked, k, filename="Ranked.txt"):
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), "w") as f:
        f.write("rank node1 node2 score\n")
        for i, (s, u, v) in enumerate(ranked[:k], start=1):
            f.write(f"{i} {u} {v} {s:.6f}\n")
    return filename


# Q62. Add the top-K predicted edges into the graph; how many edges now?
def q62_add_predicted_edges(adj, ranked, k=10):
    new = {x: list(vs) for x, vs in adj.items()}               # copy, don't touch original
    for _, u, v in ranked[:k]:
        new[u].append(v)
        new[v].append(u)
    return sum(len(vs) for vs in new.values()) // 2


# Q63. Katz BREAKDOWN for one pair: contribution of each length l = 2..6.
def q63_katz_breakdown(adj, u, v, beta=BETA, max_len=MAX_LEN):
    lv = walk_counts_from(adj, u, max_len)
    return {l: (lv[l].get(v, 0), beta ** l * lv[l].get(v, 0)) for l in range(2, max_len + 1)}


# Q64. Katz only for a GIVEN LIST of pairs (much faster than all pairs).
def q64_katz_for_pairs(adj, pairs, beta=BETA, max_len=MAX_LEN):
    cache, out = {}, []
    for u, v in pairs:
        if u not in cache:                                     # one expansion per source node
            cache[u] = walk_counts_from(adj, u, max_len)
        lv = cache[u]
        out.append((sum(beta ** l * lv[l].get(v, 0) for l in range(2, max_len + 1)), u, v))
    return out


# Q65. Compare several beta values: best edge for each.
def q65_compare_betas(adj, nodes, betas=(0.01, 0.05, 0.1)):
    return {b: rank(katz_scores(adj, nodes, beta=b))[0] for b in betas}


# Q66. Jaccard using 2-HOP neighbourhoods (neighbours + neighbours of neighbours).
def q66_two_hop_jaccard(adj, nodes):
    n1 = {x: set(adj[x]) for x in nodes}
    n2 = {x: (n1[x] | {w for z in n1[x] for w in adj[z]}) - {x} for x in nodes}
    f = lambda u, v, nbr: len(n2[u] & n2[v]) / len(n2[u] | n2[v])
    return rank(score_all_nonedges(adj, nodes, f))


# Q67. Degree histogram (degree -> how many nodes have it), bucketed by 10.
def q67_degree_histogram(adj, nodes, bucket=10):
    h = defaultdict(int)
    for x in nodes:
        h[(len(adj[x]) // bucket) * bucket] += 1
    return dict(sorted(h.items()))


# Q68. Time the two methods.
def q68_timing(adj, nodes):
    t = time.perf_counter()
    jaccard_scores(adj, nodes)
    t_jc = time.perf_counter() - t
    t = time.perf_counter()
    katz_scores(adj, nodes)
    t_ks = time.perf_counter() - t
    return round(t_jc, 3), round(t_ks, 3)


# Q69. Node ids are not 0..n-1 (or have gaps): relabel to compact ids.
def q69_reindex(adj):
    nodes = sorted(adj)
    new_id = {old: i for i, old in enumerate(nodes)}           # old -> new
    new_adj = {new_id[u]: [new_id[w] for w in adj[u]] for u in nodes}
    return new_adj, new_id


# Q70. Write predictions grouped by node:  "u: v1(score) v2(score) ..."
def q70_write_grouped(ranked, k=3, filename="Grouped.txt"):
    best = q56_top_k_per_node(ranked, k)
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), "w") as f:
        for u in sorted(best):
            f.write(f"{u}: " + " ".join(f"{v}({s:.4f})" for v, s in best[u]) + "\n")
    return filename


# =====================================================================
# G. EVEN MORE MODIFICATIONS (Q71 - Q100)
# =====================================================================

# Q71. Katz with SIMPLE paths (no repeated node), DFS from every source. Slow: keep max_len small.
def q71_katz_simple_paths(adj, nodes, beta=BETA, max_len=3):
    nbr = {x: set(adj[x]) for x in nodes}
    res = []
    for s in nodes:
        score = defaultdict(float)

        def dfs(u, depth, visited):
            for w in adj[u]:
                if w in visited:
                    continue
                if depth + 1 >= 2:
                    score[w] += beta ** (depth + 1)    # one more simple path of length depth+1
                if depth + 1 < max_len:
                    visited.add(w)
                    dfs(w, depth + 1, visited)
                    visited.remove(w)

        dfs(s, 0, {s})
        for t in nodes:
            if t > s and t not in nbr[s]:
                res.append((score.get(t, 0.0), s, t))
    return rank(res)


# Q72. Degree-normalised Katz: KS(u,v) / (d(u) * d(v)).
def q72_katz_degree_normalised(adj, nodes):
    res = [(s / (len(adj[u]) * len(adj[v])), u, v) for s, u, v in katz_scores(adj, nodes)]
    return rank(res)


# Q73. Katz using ONE path length only (say l = 3).
def q73_katz_single_length(adj, nodes, l=3, beta=BETA):
    nbr = {x: set(adj[x]) for x in nodes}
    res = []
    for s in nodes:
        lv = walk_counts_from(adj, s, l)[l]
        for t in nodes:
            if t > s and t not in nbr[s]:
                res.append(((beta ** l) * lv.get(t, 0), s, t))
    return rank(res)


# Q74. Adjacency MATRIX built from the lists; Jaccard of one pair from matrix rows.
def q74_matrix_jaccard_pair(adj, nodes, u, v):
    idx = {x: i for i, x in enumerate(nodes)}
    n = len(nodes)
    A = [[0] * n for _ in range(n)]
    for x in nodes:
        for w in adj[x]:
            A[idx[x]][idx[w]] = 1
    ru, rv = A[idx[u]], A[idx[v]]
    inter = sum(1 for a, b in zip(ru, rv) if a and b)
    union = sum(1 for a, b in zip(ru, rv) if a or b)
    return inter / union if union else 0.0


# Q75. Number of triangles in the graph:  sum over edges of |common nbrs| / 3.
def q75_triangles(adj, nodes):
    nbr = {x: set(adj[x]) for x in nodes}
    total = sum(len(nbr[u] & nbr[v]) for u in nodes for v in adj[u] if u < v)
    return total // 3


# Q76. Edge "support": existing edges with the MOST common neighbours (strongest ties).
def q76_strongest_edges(adj, nodes, k=5):
    nbr = {x: set(adj[x]) for x in nodes}
    sup = [(len(nbr[u] & nbr[v]), u, v) for u in nodes for v in adj[u] if u < v]
    return rank(sup)[:k]


# Q77. Output ALL pairs with score >= threshold (instead of top-K).
def q77_above_threshold(ranked, t=0.5):
    return [r for r in ranked if r[0] >= t]


# Q78. What percentage of non-edges has a score > 0?
def q78_percent_positive(ranked):
    return 100 * sum(1 for r in ranked if r[0] > 0) / len(ranked)


# Q79. Score distribution: how many non-edges in each 0.1-wide bucket?
def q79_score_histogram(ranked):
    h = defaultdict(int)
    for s, _, _ in ranked:
        h[min(int(s * 10), 9) / 10] += 1               # score 1.0 goes in the last bucket
    return dict(sorted(h.items()))


# Q80. Top-K but EXCLUDE some nodes (blacklist).
def q80_exclude_nodes(ranked, banned, k=5):
    banned = set(banned)
    return [r for r in ranked if r[1] not in banned and r[2] not in banned][:k]


# Q81. Predict only BETWEEN two groups of nodes A and B (bipartite prediction).
def q81_between_groups(ranked, A, B, k=5):
    A, B = set(A), set(B)
    ok = lambda u, v: (u in A and v in B) or (u in B and v in A)
    return [r for r in ranked if ok(r[1], r[2])][:k]


# Q82. Largest connected component (size + nodes).
def q82_largest_component(adj, nodes):
    seen, best = set(), []
    for s in nodes:
        if s in seen:
            continue
        comp = list(bfs_all(adj, s))
        seen.update(comp)
        if len(comp) > len(best):
            best = comp
    return len(best), sorted(best)


# Q83. Diameter = longest shortest path (BFS from every node).
def q83_diameter(adj, nodes):
    return max(max(bfs_all(adj, s).values()) for s in nodes)


# Q84. Average shortest path length over all reachable pairs.
def q84_avg_path_length(adj, nodes):
    tot = cnt = 0
    for s in nodes:
        for t, d in bfs_all(adj, s).items():
            if t != s:
                tot += d
                cnt += 1
    return tot / cnt


# Q85. Graph CENTER: node with the smallest eccentricity (max distance to any other node).
def q85_center(adj, nodes):
    ecc = {s: max(bfs_all(adj, s).values()) for s in nodes}
    c = min(ecc, key=lambda x: (ecc[x], x))
    return c, ecc[c]


# Q86. Remove a node x from the graph (work on a copy) and rescore.
def q86_remove_node(adj, x):
    return {u: [w for w in vs if w != x] for u, vs in adj.items() if u != x}


# Q87. Remove edge (u,v) and see its Jaccard score as a NON-edge.
def q87_remove_edge_rescore(adj, u, v):
    a, b = set(adj[u]) - {v}, set(adj[v]) - {u}
    union = len(a | b)
    return len(a & b) / union if union else 0.0


# Q88. Rank POSITION of a given pair in the ranking (1 = best).
def q88_rank_of_pair(ranked, u, v):
    u, v = min(u, v), max(u, v)
    for i, (s, a, b) in enumerate(ranked, start=1):
        if (a, b) == (u, v):
            return i
    return None                                         # pair is an existing edge


# Q89. EXPLAIN one pair: JC, Katz, common neighbours, degrees, distance - all in one.
def q89_explain_pair(adj, u, v, beta=BETA, max_len=MAX_LEN):
    a, b = set(adj[u]), set(adj[v])
    lv = walk_counts_from(adj, u, max_len)
    ks = sum(beta ** l * lv[l].get(v, 0) for l in range(2, max_len + 1))
    return {"common": sorted(a & b), "JC": len(a & b) / len(a | b), "Katz": ks,
            "deg": (len(a), len(b)), "dist": bfs_all(adj, u).get(v, -1)}


# Q90. Only pairs having at least m common neighbours.
def q90_min_common(adj, nodes, m=5):
    nbr = {x: set(adj[x]) for x in nodes}
    out = []
    for i, u in enumerate(nodes):
        for v in nodes[i + 1:]:
            if v not in nbr[u]:
                c = len(nbr[u] & nbr[v])
                if c >= m:
                    out.append((c / len(nbr[u] | nbr[v]), u, v))
    return rank(out)


# Q91. Combine Jaccard and Katz by RANK (Borda): smaller rank-sum = better.
def q91_borda(jc, ks, k=5):
    rj = {(u, v): i for i, (_, u, v) in enumerate(jc)}
    rk = {(u, v): i for i, (_, u, v) in enumerate(ks)}
    both = sorted(rj, key=lambda p: (rj[p] + rk[p], p))
    return [(rj[p] + rk[p], p[0], p[1]) for p in both[:k]]


# Q92. Write top-K but sorted by NODE ID instead of by score.
def q92_write_sorted_by_node(ranked, k, filename="ByNode.txt"):
    folder = os.path.dirname(os.path.abspath(__file__))
    top = sorted(ranked[:k], key=lambda x: (x[1], x[2]))
    with open(os.path.join(folder, filename), "w") as f:
        for s, u, v in top:
            f.write(f"{u} {v} {s:.6f}\n")
    return filename


# Q93. Save the adjacency lists to a file ("u: v1 v2 ...") and load them back.
def q93_save_load_adj(adj, filename="adj_lists.txt"):
    folder = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(folder, filename)
    with open(path, "w") as f:
        for u in sorted(adj):
            f.write(f"{u}: " + " ".join(map(str, sorted(adj[u]))) + "\n")
    back = {}
    with open(path) as f:
        for line in f:
            head, _, rest = line.partition(":")
            back[int(head)] = [int(x) for x in rest.split()]
    return back == {u: sorted(vs) for u, vs in adj.items()}


# Q94. Robust parsing: skip blank lines / '#' comments, accept commas or tabs as separators.
def q94_robust_parse(lines):
    edges = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.replace(",", " ").split()
        edges.append((int(p[0]), int(p[1])))
    return edges


# Q95. DIRECTED version: Jaccard on OUT-neighbours for ordered pairs (u -> v).
def q95_directed_jaccard(out_adj, nodes, k=3):
    out = {x: set(out_adj.get(x, [])) for x in nodes}
    res = []
    for u in nodes:
        for v in nodes:
            if u != v and v not in out[u]:
                union = len(out[u] | out[v])
                res.append((len(out[u] & out[v]) / union if union else 0.0, u, v))
    res.sort(key=lambda x: (-x[0], x[1], x[2]))        # note: (u,v) and (v,u) differ now
    return res[:k]


# Q96. Isolated nodes: take the node list from the stated count, not only from the file.
def q96_all_nodes(adj, n):
    nodes = list(range(1, n + 1))
    for x in nodes:
        adj[x]                                          # defaultdict creates [] for isolated nodes
    return nodes


# Q97. Only pairs at distance EXACTLY 3, ranked by Katz.
def q97_distance3_by_katz(adj, nodes, ks, k=3):
    kd = {(u, v): s for s, u, v in ks}
    out = []
    for s in nodes:
        for t, d in bfs_all(adj, s).items():
            if d == 3 and s < t:
                out.append((kd[(s, t)], s, t))
    return rank(out)[:k]


# Q98. Top-K with a HEAP (no need to sort millions of pairs); also streams, saves memory.
def q98_heap_top_k(adj, nodes, k=5):
    nbr = {x: set(adj[x]) for x in nodes}

    def stream():                                       # generator: one pair at a time
        for i, u in enumerate(nodes):
            for v in nodes[i + 1:]:
                if v not in nbr[u]:
                    yield (len(nbr[u] & nbr[v]) / len(nbr[u] | nbr[v]), u, v)

    return heapq.nsmallest(k, stream(), key=lambda x: (-x[0], x[1], x[2]))


# Q99. Show the MUTUAL FRIENDS for each of the top-K predicted edges.
def q99_mutual_friends(adj, ranked, k=3):
    return [(s, u, v, sorted(set(adj[u]) & set(adj[v]))) for s, u, v in ranked[:k]]


# Q100. Break Jaccard ties by DEGREE SUM (higher d(u)+d(v) first) instead of node ids.
def q100_tiebreak_by_degree(adj, ranked):
    return sorted(ranked, key=lambda x: (-x[0], -(len(adj[x[1]]) + len(adj[x[2]])), x[1], x[2]))


# =====================================================================
# DEMO: runs every answer once (Q01 - Q100)
# =====================================================================
def sample_graph():
    edges = [(1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (4, 5), (5, 6), (5, 7), (6, 7), (7, 8)]
    adj = defaultdict(list)
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    return adj


def sample_weighted(adj):
    wadj = defaultdict(dict)
    for u in adj:
        for v in adj[u]:
            wadj[u][v] = float(1 + (u + v) % 3)
    return wadj


def demo_part1(adj, wadj, nodes, real):
    """Runs Q01-Q50."""
    small = len(nodes) <= 50                           # heavy demos only on small graphs
    u, v = nodes[0], nodes[-1]
    x = nodes[0]

    print("Q01 top-3 Jaccard:", q01_link_prediction(adj, nodes))
    print("Q02 non-edges:", q02_count_nonedges(adj, nodes))
    print("Q03 pairs:", len(q03_pairs_once(nodes)))
    print("Q04 list cells vs matrix cells:", q04_space(adj, nodes))
    print("Q05 common/union sizes:", [len(s) for s in q05_sets(adj, u, v)])
    print("Q06 weight ignored:", q06_weights_ignored())
    print("Q07 cleaned:", q07_clean_edges([(1, 1), (1, 2), (2, 1)]))
    print("Q08 defaultdict:", q08_defaultdict())
    print("Q09 JC(u,v):", q09_jaccard_pair(adj, u, v))
    jc = rank(jaccard_scores(adj, nodes))
    print("Q10 JC range:", q10_range(jc))
    print("Q11 zero union:", q11_zero_union())
    print("Q12 pairs:", q12_pair_count(nodes))
    print("Q13 common friends:", q13_common_friends(adj, u, v))
    print("Q14 zero-score pairs:", q14_zero_count(jc))
    print("Q15 tie sort:", q15_tie_sort([(0.5, 2, 3), (0.5, 1, 4)]))
    print("Q16 katz formula:", q16_katz_formula({2: 1, 3: 2}))
    print("Q17 len-1 paths for a non-edge:", q17_len1_is_zero(adj, u, v))
    print("Q18 note:", q18_walk_vs_path_note())
    print("Q19 walks len-2 from x (first 3):", list(q19_walk_counts_from(adj, x)[2].items())[:3])
    print("Q20 beta powers:", q20_beta_powers())
    print("Q21 operations:", q21_operations(adj, nodes))
    print("Q22 beta*avg_degree:", round(q22_growth_factor(adj, nodes), 2))
    ks = rank(katz_scores(adj, nodes))
    if small:
        print("Q23 symmetric KS:", q23_symmetric(adj, nodes, u, v))
        S = q24_matrix_power_katz(adj, nodes)
        print("Q24 matrix Katz (0,last):", round(S[0][-1], 6))
    print("Q25 best Jaccard / best Katz:", q25_compare_top(adj, nodes))
    print("Q26 sort key:", q26_sort_key())
    print("Q27 folder:", q27_script_folder())
    print("Q28 fstring:", q28_fstring())
    print("Q29 __name__:", q29_main_guard())
    print("Q30 first nodes:", q30_sorted_nodes(adj)[:5])
    print("Q31 beta=0.05 best:", q31_change_beta(adj, nodes)[0])
    print("Q32 max_len=4 best:", q32_change_max_len(adj, nodes)[0])
    print("Q33 common neighbours best:", q33_common_neighbors(adj, nodes)[0])
    print("Q34 adamic-adar best:", q34_adamic_adar(adj, nodes)[0])
    print("Q35 pref. attachment best:", q35_preferential_attachment(adj, nodes)[0])
    print("Q36 resource allocation best:", q36_resource_allocation(adj, nodes)[0])
    print("Q37 top degree:", q37_top_degree(adj, nodes))
    print("Q38 top for node", x, ":", q38_top_for_node(adj, nodes, x, 3))
    print("Q39 K from argv:", q39_k_from_argv())
    print("Q40 bottom 3:", q40_bottom_k(adj, nodes, 3))
    print("Q41 combined top 3:", q41_combined(adj, nodes, 3))
    print("Q42 simple paths len 3 u->v:", q42_count_simple_paths(adj, u, v, 3))
    print("Q43 BFS distance u->v:", q43_bfs_distance(adj, u, v))
    print("Q44 non-zero Jaccard pairs:", len(q44_remove_zero(jc)))
    print("Q45 components:", q45_components(adj, nodes))
    print("Q46 avg degree, density:", q46_avg_degree_density(adj, nodes))
    print("Q47 clustering of x:", round(q47_clustering(adj, x), 4))
    print("Q48 normalized Katz top:", q48_normalize(ks)[0])
    print("Q49 precision@10:", q49_precision_at_k(adj, nodes, 10))
    print("Q50 wrote:", q50_write_one_file(jc, ks, 5))


def demo_part2(adj, wadj, nodes, real):
    """Runs Q51-Q70."""
    jc = rank(jaccard_scores(adj, nodes))
    ks = rank(katz_scores(adj, nodes))
    u, v = jc[0][1], jc[0][2]

    print("Q51 weighted Jaccard best:", q51_weighted_jaccard(wadj, nodes)[0])
    print("Q52 Sorensen best:", q52_sorensen(adj, nodes)[0])
    print("Q53 Salton best:", q53_salton(adj, nodes)[0])
    print("Q54 Hub Promoted best:", q54_hub_promoted(adj, nodes)[0])
    print("Q55 Local Path best:", q55_local_path(adj, nodes)[0])
    print("Q56 top-2 for node", nodes[0], ":", q56_top_k_per_node(jc, 2)[nodes[0]])
    d_min = 10 if real else 3
    r57, kept = q57_degree_filter(adj, nodes, d_min)
    print(f"Q57 degree>={d_min} nodes kept:", kept, "best:", r57[0])
    print("Q58 distance-2 candidates:", len(q58_distance2_candidates(adj, nodes)), "best:", q58_distance2_candidates(adj, nodes)[0])
    print("Q59 weakest existing edges:", q59_weakest_existing_edges(adj, nodes, 3))
    print("Q60 overlap Jaccard/Katz top-50:", len(q60_overlap(jc, ks, 50)))
    print("Q61 wrote:", q61_write_with_rank(jc, 5))
    print("Q62 edges after adding top-10:", q62_add_predicted_edges(adj, jc, 10))
    print("Q63 Katz breakdown for", (u, v), ":", q63_katz_breakdown(adj, u, v))
    print("Q64 Katz for pairs:", q64_katz_for_pairs(adj, [(u, v), (ks[0][1], ks[0][2])]))
    print("Q65 best per beta:", q65_compare_betas(adj, nodes))
    print("Q66 2-hop Jaccard best:", q66_two_hop_jaccard(adj, nodes)[0])
    print("Q67 degree histogram:", q67_degree_histogram(adj, nodes))
    print("Q68 timing (Jaccard s, Katz s):", q68_timing(adj, nodes))
    new_adj, mapping = q69_reindex(adj)
    print("Q69 reindexed: node", nodes[-1], "->", mapping[nodes[-1]])
    print("Q70 wrote:", q70_write_grouped(jc, 3))


def demo_part3(adj, wadj, nodes, real):
    """Runs Q71-Q100."""
    jc = rank(jaccard_scores(adj, nodes))
    ks = rank(katz_scores(adj, nodes))
    u, v = jc[0][1], jc[0][2]

    print("Q71 Katz simple paths (len<=3) best:", q71_katz_simple_paths(adj, nodes)[0])
    print("Q72 degree-normalised Katz best:", q72_katz_degree_normalised(adj, nodes)[0])
    print("Q73 Katz single length l=3 best:", q73_katz_single_length(adj, nodes)[0])
    print("Q74 matrix Jaccard of", (u, v), ":", q74_matrix_jaccard_pair(adj, nodes, u, v))
    print("Q75 triangles:", q75_triangles(adj, nodes))
    print("Q76 strongest edges:", q76_strongest_edges(adj, nodes, 3))
    print("Q77 pairs with JC >= 0.6:", len(q77_above_threshold(jc, 0.6)))
    print("Q78 % non-edges with score > 0:", round(q78_percent_positive(jc), 2))
    print("Q79 score histogram:", q79_score_histogram(jc))
    print("Q80 top-3 excluding", [u], ":", q80_exclude_nodes(jc, [u], 3))
    A, B = nodes[:len(nodes) // 2], nodes[len(nodes) // 2:]
    print("Q81 top-3 between halves:", q81_between_groups(jc, A, B, 3))
    size, comp = q82_largest_component(adj, nodes)
    print("Q82 largest component size:", size)
    print("Q83 diameter:", q83_diameter(adj, nodes))
    print("Q84 avg path length:", round(q84_avg_path_length(adj, nodes), 4))
    print("Q85 center (node, eccentricity):", q85_center(adj, nodes))
    adj2 = q86_remove_node(adj, u)
    print("Q86 nodes after removing", u, ":", len(adj2))
    a, b = nodes[0], adj[nodes[0]][0]
    print("Q87 JC of edge", (a, b), "if removed:", round(q87_remove_edge_rescore(adj, a, b), 4))
    print("Q88 rank of", (u, v), ":", q88_rank_of_pair(jc, u, v))
    print("Q89 explain pair:", q89_explain_pair(adj, u, v))
    print("Q90 pairs with >=3 common neighbours:", len(q90_min_common(adj, nodes, 3)))
    print("Q91 Borda top-3:", q91_borda(jc, ks, 3))
    print("Q92 wrote:", q92_write_sorted_by_node(jc, 5))
    print("Q93 save/load adjacency OK:", q93_save_load_adj(adj))
    print("Q94 parse:", q94_robust_parse(["# c", "", "1,2,5", "3\t4"]))
    out_adj = defaultdict(list)
    for x in nodes:
        for w in adj[x]:
            if x < w:
                out_adj[x].append(w)                    # orient every edge small -> large
    print("Q95 directed Jaccard top-3:", q95_directed_jaccard(out_adj, nodes, 3))
    print("Q96 all nodes 1..n:", len(q96_all_nodes(adj, max(nodes))))
    print("Q97 distance-3 pairs by Katz:", q97_distance3_by_katz(adj, nodes, ks, 3))
    print("Q98 heap top-3:", q98_heap_top_k(adj, nodes, 3))
    print("Q99 mutual friends (first 8):", [(s, a, b, m[:8]) for s, a, b, m in q99_mutual_friends(adj, jc, 2)])
    print("Q100 degree tie-break first 3:", q100_tiebreak_by_degree(adj, jc)[:3])


if __name__ == "__main__":
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), DATA_FILE)
    real = os.path.exists(path)
    adj = load_graph(path) if real else sample_graph()
    wadj = load_weighted_graph(path) if real else sample_weighted(adj)
    nodes = sorted(adj.keys())
    print("Graph:", len(nodes), "nodes", "(real dataset)" if real else "(built-in sample)")
    print("\n===== Q01 - Q50 =====")
    demo_part1(adj, wadj, nodes, real)
    print("\n===== Q51 - Q70 =====")
    demo_part2(adj, wadj, nodes, real)
    print("\n===== Q71 - Q100 =====")
    demo_part3(adj, wadj, nodes, real)
