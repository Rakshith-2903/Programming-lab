"""
Chanakya University - Lab Exam 3: Link Prediction
Name: Poorvith M    Reg. No.: 25UG00574

DESIGN EXPLANATION
1. The graph is stored as adjacency lists: a dictionary node -> list of neighbours.
   Weights are ignored; self edges and repeated edges are skipped. No libraries used.
2. Non-existent edges (U - E): every pair (a, b) with a < b where b is not a
   neighbour of a. Total = 327*326/2 - 5818 = 47483 pairs.
3. Jaccard: JC(a,b) = |N(a) intersect N(b)| / |N(a) union N(b)| using Python sets.
4. Katz: KS(a,b) = sum for l = 2..6 of 0.1^l * (number of paths of length l).
   Paths are counted level by level (BFS style) from every source node:
   count[v] = ways to reach v in l steps; going to l+1, each node u adds count[u]
   to every neighbour. (This counts walks, the standard Katz definition. Listing
   only simple paths would be far too slow on this dense graph.)
5. Edges are sorted by non-increasing score (ties: smaller node numbers first)
   and the top K are written to Jaccard.txt and Katz.txt.
6. Run: keep contact-high-school-proj-graph.txt in the same folder, run the file,
   enter K. Test cases (small graphs checked by hand) run automatically first.
"""
import os

DATA_FILE = "contact-high-school-proj-graph.txt"
BETA = 0.1
MAX_LEN = 6


def read_graph(filename):
    """Read lines 'i j w' and build adjacency lists (w ignored)."""
    adj = {}
    with open(filename) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            i, j = int(parts[0]), int(parts[1])
            if i == j:
                continue                          # no self edges
            adj.setdefault(i, [])
            adj.setdefault(j, [])
            if j not in adj[i]:                   # no multiple edges
                adj[i].append(j)
                adj[j].append(i)
    return adj


def non_edges(adj):
    """All pairs (a, b), a < b, that are NOT edges of the graph."""
    nodes = sorted(adj)
    result = []
    for x in range(len(nodes)):
        a = nodes[x]
        nbrs = set(adj[a])
        for y in range(x + 1, len(nodes)):
            if nodes[y] not in nbrs:
                result.append((a, nodes[y]))
    return result


def jaccard_scores(adj):
    """Returns list of (score, a, b) for every non-existent edge."""
    nset = {v: set(adj[v]) for v in adj}
    scores = []
    for (a, b) in non_edges(adj):
        union = len(nset[a] | nset[b])
        score = len(nset[a] & nset[b]) / union if union > 0 else 0.0
        scores.append((score, a, b))
    return scores


def katz_scores(adj, beta=BETA, max_len=MAX_LEN):
    """Returns list of (score, a, b) for every non-existent edge."""
    nodes = sorted(adj)
    scores = []
    for s in nodes:
        count = {v: 0 for v in nodes}
        count[s] = 1                              # level 0: only the source
        total = {v: 0.0 for v in nodes}
        for l in range(1, max_len + 1):
            nxt = {v: 0 for v in nodes}
            for u in nodes:
                if count[u] != 0:
                    for v in adj[u]:              # push count to neighbours
                        nxt[v] += count[u]
            count = nxt
            if l >= 2:                            # Katz uses l = 2..6 only
                for v in nodes:
                    total[v] += (beta ** l) * count[v]
        nbrs = set(adj[s])
        for t in nodes:
            if t > s and t not in nbrs:
                scores.append((total[t], s, t))
    return scores


def top_k(scores, k):
    """Sort by non-increasing score; ties by smaller node numbers."""
    scores.sort(key=lambda item: (-item[0], item[1], item[2]))
    return scores[:k]


def write_output(filename, title, edges):
    with open(filename, "w") as f:
        f.write(title + "\nRank  Node1  Node2  Score\n")
        for rank, (score, a, b) in enumerate(edges, 1):
            f.write("%d  %d  %d  %.6f\n" % (rank, a, b, score))


def run_tests():
    """Test cases on tiny graphs (answers checked by hand)."""
    adj = {1: [2], 2: [1, 3], 3: [2, 4], 4: [3]}   # path graph 1-2-3-4
    assert sorted(non_edges(adj)) == [(1, 3), (1, 4), (2, 4)]
    jc = {(a, b): s for (s, a, b) in jaccard_scores(adj)}
    assert jc[(1, 3)] == 0.5 and jc[(2, 4)] == 0.5 and jc[(1, 4)] == 0.0
    ks = {(a, b): s for (s, a, b) in katz_scores(adj)}
    assert ks[(1, 3)] >= 0.01 and ks[(1, 4)] >= 0.001   # 1 path of length 2 / 3
    assert len(top_k(jaccard_scores(adj), 2)) == 2       # exactly K edges
    print("All test cases passed.")


def main():
    run_tests()
    folder = os.path.dirname(os.path.abspath(__file__))
    adj = read_graph(os.path.join(folder, DATA_FILE))
    n = len(adj)
    m = sum(len(adj[v]) for v in adj) // 2
    print("Nodes:", n, "Edges:", m, "Non-existent edges:", n * (n - 1) // 2 - m)
    k = int(input("Enter K (number of top edges): "))
    jc = top_k(jaccard_scores(adj), k)
    write_output(os.path.join(folder, "Jaccard.txt"),
                 "Top %d non-existent edges by Jaccard's coefficient" % k, jc)
    ks = top_k(katz_scores(adj), k)
    write_output(os.path.join(folder, "Katz.txt"),
                 "Top %d non-existent edges by Katz score (beta = 0.1)" % k, ks)
    print("Done. Jaccard.txt and Katz.txt written.")


if __name__ == "__main__":
    main()
