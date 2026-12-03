"""
Lab Exam 3: Link Prediction (Jaccard's coefficient and Katz score)

DESIGN
------
1. Graph storage: the undirected graph is stored as adjacency lists
   (dict: node -> list of neighbours). Weights in the file are ignored
   (all edges treated as weight 1). Self edges / duplicate edges are skipped.

2. Non-existent edges (U - E): every pair (u, v) with u < v that is NOT
   an edge in G. Total = 327*326/2 - 5818.

3. Jaccard: JC(u, v) = |N(u) & N(v)| / |N(u) | N(v)|
   Neighbour sets are built once from the adjacency lists so that
   intersection/union are fast.

4. Katz: KS(u, v) = sum_{l=2..6} beta^l * (number of length-l paths u -> v)
   Counting is done level by level from each source node (BFS-like
   frontier expansion): count[l][x] = number of length-l paths from the
   source ending at x. Moving one level = for every node u in the frontier,
   add count[u] to each neighbour of u.
   NOTE: this counts walks of length exactly l (the standard Katz
   definition, same as entries of A^l). Enumerating only *simple* paths
   up to length 6 is far too slow in pure Python for this graph.

5. Ranking: sort by score (non-increasing); ties broken by node ids so
   the output is deterministic. Top K are printed and written to
   Jaccard.txt and Katz.txt in the same directory as this script.
"""

import os
from collections import defaultdict

BETA = 0.1
MAX_LEN = 6
DATA_FILE = "contact-high-school-proj-graph.txt"


def load_graph(path):
    """Read 'i j w' lines, return adjacency lists (dict node -> list)."""
    adj = defaultdict(list)
    seen = set()  # to avoid duplicate edges
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            u, v = int(parts[0]), int(parts[1])  # weight ignored
            if u == v:
                continue  # no self edges
            key = (min(u, v), max(u, v))
            if key in seen:
                continue  # no multiple edges
            seen.add(key)
            adj[u].append(v)
            adj[v].append(u)
    return adj


def jaccard_scores(adj, nodes):
    """Return list of (score, u, v) for every non-edge u < v."""
    nbr = {x: set(adj[x]) for x in nodes}  # sets for fast intersection
    result = []
    for i in range(len(nodes)):
        u = nodes[i]
        for j in range(i + 1, len(nodes)):
            v = nodes[j]
            if v in nbr[u]:
                continue  # existing edge, skip
            inter = len(nbr[u] & nbr[v])
            union = len(nbr[u] | nbr[v])
            score = inter / union if union else 0.0
            result.append((score, u, v))
    return result


def katz_scores(adj, nodes, beta=BETA, max_len=MAX_LEN):
    """Return list of (score, u, v) for every non-edge u < v."""
    nbr = {x: set(adj[x]) for x in nodes}
    result = []
    for s in nodes:
        score = defaultdict(float)
        count = {s: 1}  # paths of length 0: only s itself
        for l in range(1, max_len + 1):
            nxt = defaultdict(int)
            for u, c in count.items():
                for w in adj[u]:
                    nxt[w] += c  # extend every path by one edge
            count = nxt
            if l >= 2:
                for t, c in count.items():
                    score[t] += (beta ** l) * c
        # keep each unordered pair once (s < t), only non-edges
        for t in nodes:
            if t > s and t not in nbr[s]:
                result.append((score.get(t, 0.0), s, t))
    return result


def rank(scored):
    """Sort by score descending; ties by node ids ascending."""
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    return scored


def write_top(filename, ranked, k, header):
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), "w") as f:
        f.write(header + "\n")
        for score, u, v in ranked[:k]:
            f.write(f"{u} {v} {score:.6f}\n")


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    adj = load_graph(os.path.join(folder, DATA_FILE))
    nodes = sorted(adj.keys())
    n_edges = sum(len(adj[x]) for x in nodes) // 2
    print(f"|V| = {len(nodes)}, |E| = {n_edges}")

    k = int(input("Enter K (number of top edges to show): "))

    jc = rank(jaccard_scores(adj, nodes))
    print(f"\nTop {k} edges by Jaccard coefficient:")
    for score, u, v in jc[:k]:
        print(f"({u}, {v})  JC = {score:.6f}")
    write_top("Jaccard.txt", jc, k, "node1 node2 JC_score")

    ks = rank(katz_scores(adj, nodes))
    print(f"\nTop {k} edges by Katz score (beta={BETA}):")
    for score, u, v in ks[:k]:
        print(f"({u}, {v})  KS = {score:.6f}")
    write_top("Katz.txt", ks, k, "node1 node2 Katz_score")

    print("\nWrote Jaccard.txt and Katz.txt")


if __name__ == "__main__":
    main()
