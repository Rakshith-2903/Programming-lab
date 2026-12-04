=====================================================================
 LINK PREDICTION: 50 QUESTIONS WITH CODE SNIPPETS
=====================================================================
Each snippet replaces the named function(s) in link_prediction.py.
'In main():' blocks show the matching change inside main().
'Answer' lines explain the Think question in one or two sentences.
All 50 snippets were run against a test graph and compared with
brute-force or the original code before being included.

=====================================================================
 MEDIUM DIFFICULTY  (Q1 - Q25)
=====================================================================

---------------------------------------------------------------------
Q1. Dice coefficient instead of Jaccard
    Touch: calculate_jaccard
    Task: Replace Jaccard's Coefficient with the Sorensen-Dice coefficient
          2|G(v1) n G(v2)| / (|G(v1)| + |G(v2)|). Do not build the union
          set. Return 0.0 when both degrees are 0.
    Think: Will the top-50 ranking change compared with JC? Why or why
           not?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    total = len(g1) + len(g2)
    if total == 0:
        return 0.0
    return 2 * len(g1 & g2) / total

# Answer: Dice = 2J / (1 + J) is strictly increasing in J, so order and
#         ties are unchanged. Only the printed values change.


---------------------------------------------------------------------
Q2. Intersection by scanning the smaller set
    Touch: calculate_jaccard
    Task: Rewrite calculate_jaccard so it never builds G(v1) u G(v2).
          Count the intersection by scanning only the smaller neighbor
          set, and get the union size by inclusion-exclusion.
    Think: Which operation was the cost driver in the original, and what
           is the cost per pair now?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    small, large = (g1, g2) if len(g1) <= len(g2) else (g2, g1)
    inter = sum(1 for x in small if x in large)
    union = len(g1) + len(g2) - inter
    return inter / union if union else 0.0

# Answer: The original allocated a new union set per pair (O(d1 + d2)).
#         Now it is O(min(d1, d2)) with no allocation.


---------------------------------------------------------------------
Q3. Undefined Jaccard is skipped, not scored 0
    Touch: calculate_jaccard, calculate_all_jaccard_scores
    Task: When the union is empty, JC must be undefined (None). Such a
          candidate must be left out of the scores dict instead of being
          scored 0.
    Think: With this loader, can the union ever be empty?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    union = len(g1 | g2)
    if union == 0:
        return None
    return len(g1 & g2) / union


def calculate_all_jaccard_scores(adjacency, candidate_edges):
    scores = {}
    for (u, v) in candidate_edges:
        s = calculate_jaccard(adjacency, u, v)
        if s is not None:
            scores[(u, v)] = s
    return scores

# Answer: No. V is built only from edge endpoints, so every vertex has
#         degree >= 1 and the guard never fires on this dataset.


---------------------------------------------------------------------
Q4. Ignore hub neighbors in the intersection
    Touch: calculate_jaccard
    Task: A common neighbor z counts toward the intersection only if d(z)
          <= HUB_DEGREE (use 50). The union stays unchanged.
    Think: Can any score go up compared with the original JC? Which pairs
           lose the most?
---------------------------------------------------------------------

HUB_DEGREE = 50


def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    union = len(g1 | g2)
    if union == 0:
        return 0.0
    inter = sum(1 for z in (g1 & g2) if len(adjacency[z]) <= HUB_DEGREE)
    return inter / union

# Answer: No. The numerator can only shrink and the denominator is the
#         same. Pairs whose overlap is mostly made of hubs lose the most.


---------------------------------------------------------------------
Q5. Resource-allocation intersection
    Touch: calculate_jaccard
    Task: Replace |G(v1) n G(v2)| in the numerator by the sum of 1/d(z)
          over the common neighbors z. Keep |G(v1) u G(v2)| as the
          denominator.
    Think: Is the result still bounded by 1? Can a division by zero occur
           in 1/d(z)?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    union = len(g1 | g2)
    if union == 0:
        return 0.0
    weighted_inter = sum(1.0 / len(adjacency[z]) for z in (g1 & g2))
    return weighted_inter / union

# Answer: A common neighbor is adjacent to both v1 and v2, so d(z) >= 2:
#         no zero division, and each term <= 1/2. The score is at most JC
#         / 2 <= 0.5.


---------------------------------------------------------------------
Q6. Exact Jaccard with fractions
    Touch: calculate_jaccard, write_results
    Task: Compute JC as an exact fractions.Fraction so ties are decided
          exactly. Ranking must use the Fractions. The output file must
          still print 10-decimal floats.
    Think: Could exact arithmetic ever give a different top-50 than float
           division here? Argue using the size of the denominators.
---------------------------------------------------------------------

from fractions import Fraction


def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    union = len(g1 | g2)
    if union == 0:
        return Fraction(0)
    return Fraction(len(g1 & g2), union)


def write_results(ranked_edges, filepath, score_name):
    with open(filepath, "w") as f:
        f.write(f"# Top {len(ranked_edges)} nonexistent edges ranked by {score_name} "
                f"(non-increasing order)\n")
        f.write(f"# rank\tv1\tv2\t{score_name}\n")
        for rank, ((v1, v2), score) in enumerate(ranked_edges, start=1):
            f.write(f"{rank}\t{v1}\t{v2}\t{float(score):.10f}\n")

# Answer: No. The union is at most |V| - 2 = 325, so two different
#         fractions differ by at least 1/325^2 (about 9.5e-6), far above
#         float error (about 1e-16).


---------------------------------------------------------------------
Q7. Round-then-rank with stable order
    Touch: rank_edges, main
    Task: Make rank_edges treat scores equal up to 10 decimals as ties,
          and keep tied edges in candidate order (the order they were
          generated) with no extra key. main must build both score dicts
          in candidate order.
    Think: Why is the Katz dict NOT in candidate order in the current
           code?
---------------------------------------------------------------------

def rank_edges(scores_by_edge, k=None):
    # sorted() is stable: edges tied after rounding keep their incoming order
    ranked = sorted(scores_by_edge.items(), key=lambda item: -round(item[1], 10))
    if k is not None:
        ranked = ranked[:k]
    return ranked

# --- In main(): ---
    katz_scores = {e: all_katz_scores.get(e, 0.0) for e in nonexistent_edges}

# Answer: The Katz dict is filled source by source in propagation order,
#         and zero-score edges are appended at the end by setdefault.


---------------------------------------------------------------------
Q8. Keep all ties at the cutoff
    Touch: rank_edges
    Task: If the k-th and (k+1)-th edges have the same score, rank_edges
          must return every edge tied with the k-th one (so more than k
          edges may come back). Guard k <= 0.
    Think: Does the header line written by write_results still tell the
           truth?
---------------------------------------------------------------------

def rank_edges(scores_by_edge, k=None):
    ranked = sorted(scores_by_edge.items(), key=lambda item: item[1], reverse=True)
    if k is None:
        return ranked
    if k <= 0 or not ranked:
        return []
    if k >= len(ranked):
        return ranked
    cutoff = ranked[k - 1][1]
    end = k
    while end < len(ranked) and ranked[end][1] == cutoff:
        end += 1
    return ranked[:end]

# Answer: Yes. The header prints len(ranked_edges), so it says "Top N"
#         with the real N, which may exceed K.


---------------------------------------------------------------------
Q9. Max-normalized scores in the output
    Touch: write_results
    Task: write_results prints each score divided by the top-ranked score,
          so the first line is 1.0. Handle a list whose top score is 0
          safely. Ranking is untouched.
    Think: Does the order of lines change? What should the column name
           say?
---------------------------------------------------------------------

def write_results(ranked_edges, filepath, score_name):
    top = ranked_edges[0][1] if ranked_edges else 0.0
    with open(filepath, "w") as f:
        f.write(f"# Top {len(ranked_edges)} nonexistent edges ranked by {score_name} "
                f"(non-increasing order)\n")
        f.write(f"# rank\tv1\tv2\t{score_name}/max\n")
        for rank, ((v1, v2), score) in enumerate(ranked_edges, start=1):
            value = score / top if top > 0 else 0.0
            f.write(f"{rank}\t{v1}\t{v2}\t{value:.10f}\n")

# Answer: Dividing by a positive constant keeps the order. The column
#         should say that it is relative (score/max).


---------------------------------------------------------------------
Q10. Tolerant file parsing
    Touch: load_graph
    Task: load_graph must skip blank lines and lines starting with '#' or
          '%', accept commas or whitespace as separators, ignore lines
          with fewer than two fields, and skip lines whose first two
          fields are not integers.
    Think: What kind of data problem does this hide silently?
---------------------------------------------------------------------

def load_graph(filepath):
    V = set()
    E = set()
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line[0] in "#%":
                continue
            parts = line.replace(",", " ").split()
            if len(parts) < 2:
                continue
            try:
                i, j = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            if i == j:
                continue
            V.add(i)
            V.add(j)
            E.add((min(i, j), max(i, j)))
    return V, E

# Answer: Truncated or corrupt rows disappear without any warning, so |E|
#         can be silently too small.


---------------------------------------------------------------------
Q11. Keep edges at or above the mean weight
    Touch: load_graph
    Task: Keep an edge only if its weight is >= the mean weight of all
          non-loop lines in the file. This needs two passes over the data.
          Vertices must come only from kept edges.
    Think: Which statistic from the first pass is needed, and why can't a
           single pass decide?
---------------------------------------------------------------------

def load_graph(filepath):
    rows = []
    total = 0.0
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3:
                continue
            i, j, w = int(parts[0]), int(parts[1]), float(parts[2])
            if i == j:
                continue
            rows.append((i, j, w))
            total += w
    mean_w = total / len(rows) if rows else 0.0

    V, E = set(), set()
    for i, j, w in rows:
        if w >= mean_w:
            V.add(i)
            V.add(j)
            E.add((min(i, j), max(i, j)))
    return V, E

# Answer: The mean of all weights. The decision for the first line depends
#         on lines not yet read.


---------------------------------------------------------------------
Q12. Summed duplicate weights
    Touch: load_graph
    Task: If an unordered pair appears on several lines, add the weights.
          Keep the pair only if the total is >= 5. Apply the (min, max)
          form before summing so (a, b) and (b, a) are the same pair.
    Think: When does this give exactly the same graph as a plain "w >= 5"
           filter?
---------------------------------------------------------------------

MIN_TOTAL_WEIGHT = 5


def load_graph(filepath):
    totals = defaultdict(float)
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3:
                continue
            i, j, w = int(parts[0]), int(parts[1]), float(parts[2])
            if i == j:
                continue
            totals[(min(i, j), max(i, j))] += w
    E = {e for e, t in totals.items() if t >= MIN_TOTAL_WEIGHT}
    V = {x for e in E for x in e}
    return V, E

# Answer: When every unordered pair appears on exactly one line.


---------------------------------------------------------------------
Q13. Single-pass low-degree removal
    Touch: load_graph
    Task: After loading, remove every vertex whose degree in the loaded
          graph is < 10, together with its edges. Do it in ONE pass (do
          not repeat on the reduced graph). A vertex left with no edges
          must not stay in V.
    Think: After the pass, can a remaining vertex have degree < 10? How
           must V be recomputed?
---------------------------------------------------------------------

MIN_DEGREE = 10


def load_graph(filepath):
    V0, E0 = set(), set()
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            i, j = int(parts[0]), int(parts[1])
            if i == j:
                continue
            V0.add(i)
            V0.add(j)
            E0.add((min(i, j), max(i, j)))

    deg = defaultdict(int)
    for u, v in E0:
        deg[u] += 1
        deg[v] += 1
    keep = {x for x in V0 if deg[x] >= MIN_DEGREE}
    E = {(u, v) for (u, v) in E0 if u in keep and v in keep}
    V = {x for e in E for x in e}          # recomputed from E, not from `keep`
    return V, E

# Answer: Yes. Degrees were measured before removal, so survivors can drop
#         below 10 or even reach 0. V must come from the surviving edges.


---------------------------------------------------------------------
Q14. Allow self-loops
    Touch: load_graph, degree
    Task: Stop discarding i == j. A loop adds the vertex to its own
          neighbor set (once). degree() must count a loop twice. Candidate
          generation stays over distinct pairs.
    Think: Does a loop at u change JC(u, v) for a non-adjacent v? Does it
           change Katz, and for which path lengths?
---------------------------------------------------------------------

def load_graph(filepath):
    V = set()
    E = set()
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            i, j = int(parts[0]), int(parts[1])
            V.add(i)
            V.add(j)
            E.add((min(i, j), max(i, j)))      # (i, i) is now allowed
    return V, E


def degree(adjacency, v):
    # a loop counts twice
    return len(adjacency[v]) + (1 if v in adjacency[v] else 0)

# Answer: build_adjacency_list needs no change: adding u to adjacency[u]
#         twice stores it once. JC: u is in G(u) but not in G(v) (not
#         adjacent), so the intersection is unchanged while the union
#         grows, so JC drops. Katz: l = 2 is unchanged (v1-x-v2 with x =
#         v1 needs v1 ~ v2); from l = 3 on the walk can use the loop, so
#         counts rise.


---------------------------------------------------------------------
Q15. Candidates only among vertices of degree >= 20
    Touch: generate_nonexistent_edges, main
    Task: Candidate generation only considers pairs where both endpoints
          have degree >= 20 (measured in the full graph). Katz walks still
          use the whole graph.
    Think: Why must the degree filter run before the double loop? Why is
           it wrong to delete low-degree vertices from the graph instead?
---------------------------------------------------------------------

MIN_CANDIDATE_DEGREE = 20


def generate_nonexistent_edges(V, E, adjacency):
    nodes = sorted(v for v in V if len(adjacency[v]) >= MIN_CANDIDATE_DEGREE)
    nonexistent = []
    for a in range(len(nodes)):
        for b in range(a + 1, len(nodes)):
            edge = (nodes[a], nodes[b])
            if edge not in E:
                nonexistent.append(edge)
    return nonexistent

# --- In main(): ---
    nonexistent_edges = generate_nonexistent_edges(V, E, adjacency)

# Answer: Filtering first shrinks the O(n^2) loop to O(m^2). Deleting
#         vertices would change neighborhoods and remove walks through
#         them, so Jaccard and Katz values would change.


---------------------------------------------------------------------
Q16. Lazy candidate generation
    Touch: generate_nonexistent_edges, main
    Task: Make generate_nonexistent_edges a generator and never keep the
          full candidate list. main must still print |U - E| and both
          scorers must still see every candidate.
    Think: Why does a generator break the current main?
---------------------------------------------------------------------

def generate_nonexistent_edges(V, E):
    nodes = sorted(V)
    for a in range(len(nodes)):
        for b in range(a + 1, len(nodes)):
            edge = (nodes[a], nodes[b])
            if edge not in E:
                yield edge

# --- In main(): ---
    n = len(V)
    print(f"|U - E| (nonexistent edges) = {n * (n - 1) // 2 - len(E)}")

    jaccard_scores = calculate_all_jaccard_scores(
        adjacency, generate_nonexistent_edges(V, E))          # fresh generator

    all_katz_scores = calculate_all_katz_scores(adjacency, V)
    katz_scores = {e: s for e, s in all_katz_scores.items() if e not in E}
    for edge in generate_nonexistent_edges(V, E):             # fresh generator
        katz_scores.setdefault(edge, 0.0)

# Answer: A generator is exhausted after one pass, but main uses the
#         candidates several times (len, Jaccard, set(), zero-fill). Count
#         them with n(n-1)/2 - |E|, create a fresh generator per consumer,
#         and test membership with "edge not in E".


---------------------------------------------------------------------
Q17. Katz over l = 3..5 with beta = 0.05 and early stop
    Touch: constants, _propagate_walk_counts
    Task: Change the Katz settings to l = 3..5 and beta = 0.05, and make
          the propagation stop as soon as the walk frontier becomes empty.
    Think: Can the frontier become empty for a non-isolated source in an
           undirected graph?
---------------------------------------------------------------------

BETA = 0.05
MIN_PATH_LENGTH = 3
MAX_PATH_LENGTH = 5


def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1}
    for length in range(1, max_length + 1):
        nxt = defaultdict(int)
        for node, ways in current.items():
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        current = dict(nxt)
        if not current:                 # frontier died: all longer lengths are empty
            break
        counts_by_length[length] = current
    return counts_by_length

# Answer: No. In an undirected graph a walk can always step back along the
#         edge it came from, so only an isolated source dies. Lengths 1
#         and 2 must still be propagated even though they are not summed.


---------------------------------------------------------------------
Q18. Explicit per-length weights
    Touch: calculate_katz_for_source, calculate_all_katz_scores
    Task: Replace beta^l by the table {2: 0.2, 3: 0.1, 4: 0.05, 5: 0.02,
          6: 0.01}. beta is no longer a parameter, and the range of l must
          come from the table.
    Think: Which signatures change, and what happens to main?
---------------------------------------------------------------------

LENGTH_WEIGHTS = {2: 0.2, 3: 0.1, 4: 0.05, 5: 0.02, 6: 0.01}


def calculate_katz_for_source(adjacency, source, weights):
    max_length = max(weights)
    counts_by_length = _propagate_walk_counts(adjacency, source, max_length)
    katz_scores = defaultdict(float)
    for length, weight in weights.items():
        for v, num_walks in counts_by_length.get(length, {}).items():
            katz_scores[v] += weight * num_walks
    return katz_scores


def calculate_all_katz_scores(adjacency, V, weights=LENGTH_WEIGHTS):
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(adjacency, source, weights)
        for v, score in per_source.items():
            if v > source:
                scores[(source, v)] = score
    return scores

# Answer: Both Katz functions lose beta/min_length/max_length. main is
#         unchanged because it only calls
#         calculate_all_katz_scores(adjacency, V).


---------------------------------------------------------------------
Q19. Accurate summation with fsum
    Touch: calculate_katz_for_source
    Task: Collect each vertex's Katz contributions (one per length) in a
          list and combine them with math.fsum instead of repeated +=.
    Think: Can this change which edges tie? Is the difference visible at
           10 decimals?
---------------------------------------------------------------------

from math import fsum


def calculate_katz_for_source(adjacency, source, beta, min_length, max_length):
    counts_by_length = _propagate_walk_counts(adjacency, source, max_length)
    parts = defaultdict(list)
    for length in range(min_length, max_length + 1):
        weight = beta ** length
        for v, num_walks in counts_by_length.get(length, {}).items():
            parts[v].append(weight * num_walks)
    return {v: fsum(p) for v, p in parts.items()}

# Answer: Yes, it can break or create near-ties at the 1e-13 level,
#         because fsum gives the correctly rounded sum. The difference is
#         invisible at 10 decimals.


---------------------------------------------------------------------
Q20. Walks that never return to the source
    Touch: _propagate_walk_counts
    Task: Count only walks that never step back onto the source vertex.
          Everything else (lengths, weights, output) stays the same.
    Think: For a non-adjacent pair, which of the terms l = 2 and l = 3 are
           unaffected, and why?
---------------------------------------------------------------------

def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1}
    for length in range(1, max_length + 1):
        nxt = defaultdict(int)
        for node, ways in current.items():
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        nxt.pop(source, None)           # forbid arriving at the source
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length

# Answer: l = 2: v1-a-v2 never touches v1 again. l = 3: returning to v1 at
#         step 2 means the last step is v1-v2, which is not an edge. So
#         only l >= 4 changes.


---------------------------------------------------------------------
Q21. Break ties by number of common neighbors
    Touch: rank_edges, main
    Task: When two edges have the same score, rank_edges must prefer the
          one whose endpoints share more common neighbors, then the
          smaller v1, then the smaller v2. rank_edges receives adjacency
          as an extra argument.
    Think: Can equal Jaccard scores come from different intersection
           sizes? Give an example.
---------------------------------------------------------------------

def rank_edges(scores_by_edge, k=None, adjacency=None):
    def key(item):
        (u, v), score = item
        common = len(adjacency[u] & adjacency[v]) if adjacency is not None else 0
        return (-score, -common, u, v)

    ranked = sorted(scores_by_edge.items(), key=key)
    if k is not None:
        ranked = ranked[:k]
    return ranked

# --- In main(): ---
    ranked_jaccard = rank_edges(jaccard_scores, k=k, adjacency=adjacency)

# Answer: Yes: 1/2 (inter 1, union 2) and 2/4 (inter 2, union 4) are equal
#         scores with different overlaps. The larger overlap is stronger
#         evidence.


---------------------------------------------------------------------
Q22. Disjoint shortcut
    Touch: calculate_jaccard
    Task: Return 0.0 immediately when G(v1) and G(v2) are disjoint (use
          isdisjoint). Otherwise compute the ratio normally. The explicit
          "empty union" guard must disappear.
    Think: Why is the guard unnecessary now?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    if g1.isdisjoint(g2):
        return 0.0
    return len(g1 & g2) / len(g1 | g2)

# Answer: A non-empty intersection means both sets are non-empty, so the
#         union has at least 1 element. Two empty sets are disjoint and
#         already return 0.0.


---------------------------------------------------------------------
Q23. Laplace-smoothed Jaccard
    Touch: calculate_jaccard
    Task: Use (|G(v1) n G(v2)| + 1) / (|G(v1) u G(v2)| + 2).
    Think: Is the new ranking a monotone transform of the old one? Can a
           pair with no common neighbors outrank a pair that has some?
---------------------------------------------------------------------

def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    return (len(g1 & g2) + 1) / (len(g1 | g2) + 2)

# Answer: No, (i+1)/(u+2) is not a function of i/u. Example: i = 0, u = 4
#         gives 0.167 while i = 1, u = 20 gives 0.091, so a small disjoint
#         pair outranks an overlapping large pair. The denominator is
#         always >= 2, so no guard is needed.


---------------------------------------------------------------------
Q24. Minimum evidence for Jaccard
    Touch: calculate_jaccard
    Task: JC must be 0.0 unless the two endpoints share at least
          MIN_COMMON = 3 common neighbors.
    Think: How can you tell, using only your existing Jaccard.txt, whether
           the top-50 can change?
---------------------------------------------------------------------

MIN_COMMON = 3


def calculate_jaccard(adjacency, v1, v2):
    g1, g2 = adjacency[v1], adjacency[v2]
    inter = len(g1 & g2)
    if inter < MIN_COMMON:
        return 0.0
    return inter / len(g1 | g2)

# Answer: A pair with <= 2 common neighbors and JC >= 0.5087 would need
#         |union| <= 3, so both endpoints would have degree <= 3. Check
#         that no endpoint in your top-50 is that small.


---------------------------------------------------------------------
Q25. Memory-lean propagation
    Touch: _propagate_walk_counts, calculate_katz_for_source, count_paths
    Task: Merge _propagate_walk_counts into calculate_katz_for_source so
          only the current level is kept and scores are accumulated on the
          fly. count_paths must keep working.
    Think: What is the peak number of stored dictionaries per source
           before and after?
---------------------------------------------------------------------

def calculate_katz_for_source(adjacency, source, beta, min_length, max_length):
    scores = defaultdict(float)
    current = {source: 1}
    for length in range(1, max_length + 1):
        nxt = defaultdict(int)
        for node, ways in current.items():
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        current = nxt                      # previous level is dropped here
        if length >= min_length:
            weight = beta ** length
            for v, ways in current.items():
                scores[v] += weight * ways
    return scores


def count_paths(adjacency, v1, v2, length):
    current = {v1: 1}
    for _ in range(length):
        nxt = defaultdict(int)
        for node, ways in current.items():
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        current = nxt
    return current.get(v2, 0)

# Answer: Before: up to 6 per-length dicts kept at once. After: 2 at a
#         time (current and next).


=====================================================================
 HIGH DIFFICULTY  (Q26 - Q50)
=====================================================================

---------------------------------------------------------------------
Q26. Sorted-list adjacency with merge-based Jaccard
    Touch: build_adjacency_list, calculate_jaccard
    Task: Store adjacency[v] as a sorted list instead of a set. Rewrite
          calculate_jaccard as a two-pointer merge with no set operations.
    Think: Which other functions use adjacency, and do they still work
           with lists? What is the per-pair cost compared with sets?
---------------------------------------------------------------------

def build_adjacency_list(V, E):
    adjacency = {v: [] for v in V}
    for (u, v) in E:
        adjacency[u].append(v)
        adjacency[v].append(u)
    for v in adjacency:
        adjacency[v].sort()
    return adjacency


def calculate_jaccard(adjacency, v1, v2):
    a, b = adjacency[v1], adjacency[v2]
    i = j = inter = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            inter += 1
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    union = len(a) + len(b) - inter
    return inter / union if union else 0.0

# Answer: Katz propagation, degree() and candidate generation only iterate
#         or call len, so they work unchanged. Merge cost is O(d1 + d2) in
#         pure Python, usually slower than C-level set intersection, but
#         it needs no hashing and no allocation.


---------------------------------------------------------------------
Q27. Weighted Jaccard
    Touch: load_graph, build_adjacency_list, calculate_jaccard
    Task: Use the weight column. E becomes a dict {(u, v): w} (repeated
          pairs add up) and adjacency[v] becomes {neighbor: w}. Use JC =
          sum over x of min(w(v1,x), w(v2,x)) / sum over x of max(...),
          for x in G(v1) u G(v2) (missing weight = 0).
    Think: Which existing code breaks and which keeps working because of
           how Python treats dicts?
---------------------------------------------------------------------

def load_graph(filepath):
    V, E = set(), {}
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3:
                continue
            i, j, w = int(parts[0]), int(parts[1]), float(parts[2])
            if i == j:
                continue
            V.add(i)
            V.add(j)
            e = (min(i, j), max(i, j))
            E[e] = E.get(e, 0.0) + w
    return V, E


def build_adjacency_list(V, E):
    adjacency = {v: {} for v in V}
    for (u, v), w in E.items():
        adjacency[u][v] = w
        adjacency[v][u] = w
    return adjacency


def calculate_jaccard(adjacency, v1, v2):
    a, b = adjacency[v1], adjacency[v2]
    keys = a.keys() | b.keys()
    num = sum(min(a.get(x, 0.0), b.get(x, 0.0)) for x in keys)
    den = sum(max(a.get(x, 0.0), b.get(x, 0.0)) for x in keys)
    return num / den if den else 0.0

# Answer: build_adjacency_list must iterate E.items(). "edge not in E",
#         len(E), len(adjacency[v]) and "for nb in adjacency[node]"
#         (iterates keys) all keep working. With all weights 1 the result
#         equals ordinary Jaccard.


---------------------------------------------------------------------
Q28. Two-hop neighborhood Jaccard
    Touch: calculate_all_jaccard_scores (and a helper)
    Task: Define G2(v) = all vertices within distance 1 or 2 of v,
          excluding v itself, and compute JC on G2 sets. Build each G2
          once per vertex, not once per pair.
    Think: In a graph with 327 vertices and average degree about 36, what
           happens to the score spread?
---------------------------------------------------------------------

def two_hop_neighborhood(adjacency, v):
    reach = set(adjacency[v])
    for u in adjacency[v]:
        reach |= adjacency[u]
    reach.discard(v)
    return reach


def calculate_all_jaccard_scores(adjacency, candidate_edges):
    cache = {v: two_hop_neighborhood(adjacency, v) for v in adjacency}
    scores = {}
    for (u, v) in candidate_edges:
        a, b = cache[u], cache[v]
        union = len(a | b)
        scores[(u, v)] = len(a & b) / union if union else 0.0
    return scores

# Answer: The two-hop sets cover most of the graph, so almost every pair
#         gets a score close to 1 and the ranking loses discrimination
#         (many near-ties).


---------------------------------------------------------------------
Q29. Streaming top-K Jaccard
    Touch: calculate_all_jaccard_scores -> top_k_jaccard, main
    Task: Do not build the dict of ~47,000 Jaccard scores. Stream over the
          candidates and keep only the k best with a heap (standard
          library). Tie-break: larger score first, then smaller v1, then
          smaller v2.
    Think: How does the tie-break interact with a min-heap of tuples?
---------------------------------------------------------------------

import heapq


def top_k_jaccard(adjacency, candidate_edges, k):
    heap = []                                   # worst of the kept k is heap[0]
    for (u, v) in candidate_edges:
        entry = (calculate_jaccard(adjacency, u, v), -u, -v)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    heap.sort(reverse=True)
    return [((-nu, -nv), score) for score, nu, nv in heap]

# --- In main(): ---
    ranked_jaccard = top_k_jaccard(adjacency, nonexistent_edges, k)

# Answer: The worst entry must be the smallest tuple: lowest score, then
#         LARGEST v1, then LARGEST v2. Negating v1 and v2 turns "smaller
#         id is better" into "larger tuple is better". Memory is O(k)
#         instead of O(|U - E|).


---------------------------------------------------------------------
Q30. Directed graph
    Touch: load_graph, build_adjacency_list, generate_nonexistent_edges, calculate_all_katz_scores
    Task: Treat each line "i j w" as an arc i -> j. E stores ordered
          pairs, adjacency[v] holds out-neighbors, candidates are ordered
          pairs (u, v), u != v, with (u, v) not in E, Jaccard uses out-
          neighbor sets, and Katz counts directed walks. Fix everything
          that assumed u < v.
    Think: How large is |U - E| now? Will JC(u, v) and JC(v, u) tie?
---------------------------------------------------------------------

def load_graph(filepath):
    V, E = set(), set()
    with open(filepath, "r") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 2:
                continue
            i, j = int(parts[0]), int(parts[1])
            if i == j:
                continue
            V.add(i)
            V.add(j)
            E.add((i, j))                       # ordered pair: arc i -> j
    return V, E


def build_adjacency_list(V, E):
    adjacency = {v: set() for v in V}
    for (u, v) in E:
        adjacency[u].add(v)                     # out-neighbors only
    return adjacency


def generate_nonexistent_edges(V, E):
    nodes = sorted(V)
    return [(u, v) for u in nodes for v in nodes if u != v and (u, v) not in E]


def calculate_all_katz_scores(adjacency, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(
            adjacency, source, beta, min_length, max_length)
        for v, score in per_source.items():
            if v != source:                     # keep both directions
                scores[(source, v)] = score
    return scores

# Answer: |U - E| = n(n-1) - |E|, roughly double. JC(u, v) uses only out-
#         neighbor sets, so it is symmetric and both orientations tie.
#         Katz is generally NOT symmetric in a directed graph, so the "v >
#         source" shortcut must go.


---------------------------------------------------------------------
Q31. Weighted Katz
    Touch: _propagate_walk_counts (assumes the weighted adjacency of Q27)
    Task: Assume adjacency[v] = {neighbor: weight} as in Q27. A walk's
          weight is the product of its edge weights, and the Katz score
          uses the summed walk weights instead of walk counts.
    Think: With weights bigger than 1, is beta = 0.1 still a sensible
           choice? What does the score scale with?
---------------------------------------------------------------------

def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1.0}
    for length in range(1, max_length + 1):
        nxt = defaultdict(float)
        for node, ways in current.items():
            for neighbor, w in adjacency[node].items():
                nxt[neighbor] += ways * w
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length

# Answer: Each step multiplies by a weight, so the l-th term scales like
#         (beta * typical weight * degree)^l. With weights well above 1,
#         beta = 0.1 gives very large scores dominated by long walks; beta
#         should be rescaled by the typical weight.


---------------------------------------------------------------------
Q32. Random-walk (transition-probability) propagation
    Touch: _propagate_walk_counts, calculate_all_katz_scores
    Task: Replace walk counts by walk probabilities: each step splits a
          vertex's mass equally among its neighbors. The final pair score
          must still be symmetric, without running a second propagation
          for the reverse direction.
    Think: Is P_l(u, v) = P_l(v, u)? What identity lets you symmetrize
           using degrees only?
---------------------------------------------------------------------

def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1.0}
    for length in range(1, max_length + 1):
        nxt = defaultdict(float)
        for node, mass in current.items():
            share = mass / len(adjacency[node])
            for neighbor in adjacency[node]:
                nxt[neighbor] += share
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length


def calculate_all_katz_scores(adjacency, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(
            adjacency, source, beta, min_length, max_length)
        d_s = len(adjacency[source])
        for v, score in per_source.items():
            if v > source:
                # S(u,v) + S(v,u) = S(u,v) * (1 + d(u)/d(v))
                scores[(source, v)] = score * (1.0 + d_s / len(adjacency[v]))
    return scores

# Answer: No. Reversibility of the random walk gives d(u) * P_l(u, v) =
#         d(v) * P_l(v, u). Since this holds for every l, S(v, u) = S(u,
#         v) * d(u) / d(v), so the symmetric sum is S(u, v) * (1 +
#         d(u)/d(v)).


---------------------------------------------------------------------
Q33. Katz that cannot pass through hubs
    Touch: _propagate_walk_counts
    Task: Walks may END on a high-degree vertex (degree > HUB_DEGREE = 60)
          but may not continue through one, except that the starting
          vertex may of course leave itself.
    Think: Which candidate edges are affected most? Does a hub as the
           source still work?
---------------------------------------------------------------------

HUB_DEGREE = 60


def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1}
    for length in range(1, max_length + 1):
        nxt = defaultdict(int)
        for node, ways in current.items():
            if length > 1 and len(adjacency[node]) > HUB_DEGREE:
                continue                  # may end on a hub, never pass through it
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length

# Answer: Pairs whose connections run mostly through hubs lose most walks.
#         A hub source still works because only the first step (length ==
#         1) is exempt. Pairs that END at a hub still get credit for
#         direct arrivals.


---------------------------------------------------------------------
Q34. List-based Katz with compact ids
    Touch: calculate_all_katz_scores
    Task: Relabel vertices to 0..n-1 inside calculate_all_katz_scores and
          run the propagation on plain lists (no dicts). Map the ids back
          in the returned dict. Results must match the original.
    Think: Where do the savings come from, and what could go wrong if
           vertex ids are not contiguous?
---------------------------------------------------------------------

def calculate_all_katz_scores(adjacency, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    nodes = sorted(V)
    index = {v: i for i, v in enumerate(nodes)}
    nbrs = [[index[w] for w in adjacency[v]] for v in nodes]
    n = len(nodes)
    weights = {l: beta ** l for l in range(min_length, max_length + 1)}

    scores = {}
    for s in range(n):
        current = [0] * n
        current[s] = 1
        total = [0.0] * n
        for length in range(1, max_length + 1):
            nxt = [0] * n
            for node in range(n):
                ways = current[node]
                if ways:
                    for nb in nbrs[node]:
                        nxt[nb] += ways
            current = nxt
            if length >= min_length:
                w = weights[length]
                for t in range(s + 1, n):
                    total[t] += w * current[t]
        for t in range(s + 1, n):
            scores[(nodes[s], nodes[t])] = total[t]
    return scores

# Answer: Lists replace hashing with indexing. Indexing a list by a raw
#         vertex id would break (or waste memory) when ids are not 0..n-1,
#         which is why the compact index map is needed. Every pair gets an
#         entry (zeros included), so main's setdefault fill becomes a no-
#         op.


---------------------------------------------------------------------
Q35. Level-synchronous Katz for all sources
    Touch: calculate_all_katz_scores
    Task: Instead of one propagation per source, compute W_l for all
          sources together with the recurrence W_l[s][t] = sum over
          neighbors nb of s of W_(l-1)[nb][t]. Keep only two levels in
          memory. Results must equal the original.
    Think: Why is this recurrence correct? What is the cost per level?
---------------------------------------------------------------------

def calculate_all_katz_scores(adjacency, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    nodes = sorted(V)
    prev = {s: {s: 1} for s in nodes}          # walks of length 0
    totals = defaultdict(float)
    for length in range(1, max_length + 1):
        cur = {}
        for s in nodes:
            row = defaultdict(int)
            for nb in adjacency[s]:
                for t, c in prev[nb].items():
                    row[t] += c
            cur[s] = row
        if length >= min_length:
            weight = beta ** length
            for s in nodes:
                for t, c in cur[s].items():
                    if t > s:
                        totals[(s, t)] += weight * c
        prev = cur
    return dict(totals)

# Answer: A walk of length l from s is a first step to some neighbor nb
#         followed by a walk of length l-1 from nb. Each level costs about
#         sum over s of d(s) * row_size, i.e. O(|E| * n) overall per
#         level.


---------------------------------------------------------------------
Q36. Candidates at shortest distance exactly 3
    Touch: generate_nonexistent_edges, main
    Task: The candidate set U - E contains only pairs whose shortest-path
          distance is exactly 3. Use a BFS to depth 3 from each vertex; do
          not build all pairs first. Each pair must appear once as (u, v)
          with u < v.
    Think: What will the Jaccard file look like for these pairs, and can
           the candidate set be empty here?
---------------------------------------------------------------------

def generate_nonexistent_edges(adjacency):
    candidates = []
    for s in sorted(adjacency):
        dist = {s: 0}
        frontier = [s]
        for d in (1, 2, 3):
            nxt = []
            for node in frontier:
                for nb in adjacency[node]:
                    if nb not in dist:
                        dist[nb] = d
                        nxt.append(nb)
            frontier = nxt                      # exactly the vertices at distance d
        candidates.extend((s, t) for t in frontier if t > s)
    return sorted(candidates)

# --- In main(): ---
    nonexistent_edges = generate_nonexistent_edges(adjacency)

# Answer: Two vertices at distance 3 share no neighbor, so every JC is 0
#         and the ranking is just tie order. Katz still separates them
#         (walks of length 3..6). With about 36 neighbors per vertex on
#         327 vertices, very few or no pairs may be this far apart, so the
#         code must cope with fewer than K candidates.


---------------------------------------------------------------------
Q37. Iterative k-core pruning
    Touch: main (plus a helper)
    Task: Before scoring, prune the graph to its 20-core: repeatedly
          remove vertices of degree < 20 (degrees recomputed after each
          removal) until none remain. Rebuild V, E and adjacency from the
          core.
    Think: Why is this different from Q13's single pass? How do you avoid
           re-scanning the whole graph after each removal?
---------------------------------------------------------------------

CORE_K = 20


def k_core_vertices(adjacency, k):
    degree_left = {v: len(nbrs) for v, nbrs in adjacency.items()}
    removed = {v for v, d in degree_left.items() if d < k}
    stack = list(removed)
    while stack:
        v = stack.pop()
        for nb in adjacency[v]:
            if nb not in removed:
                degree_left[nb] -= 1
                if degree_left[nb] < k:
                    removed.add(nb)
                    stack.append(nb)
    return {v for v in adjacency if v not in removed}

# --- In main(): ---
    adjacency = build_adjacency_list(V, E)
    core = k_core_vertices(adjacency, CORE_K)
    V = core
    E = {(u, v) for (u, v) in E if u in core and v in core}
    adjacency = build_adjacency_list(V, E)

# Answer: Removing a vertex lowers its neighbors' degrees, which can push
#         them below k and cascade, so one pass is not enough. A stack
#         plus a decrementing degree counter makes the whole computation
#         O(|V| + |E|).


---------------------------------------------------------------------
Q38. Largest connected component only
    Touch: main (plus a helper)
    Task: Restrict the graph to its largest connected component (find it
          with an iterative DFS/BFS). V, E and adjacency must all be
          rebuilt from it before candidates are generated.
    Think: If the graph is already connected, which outputs change? If
           not, what happens to pairs in different components?
---------------------------------------------------------------------

def largest_component_vertices(adjacency):
    seen = set()
    best = set()
    for s in sorted(adjacency):
        if s in seen:
            continue
        comp = {s}
        stack = [s]
        while stack:
            x = stack.pop()
            for nb in adjacency[x]:
                if nb not in comp:
                    comp.add(nb)
                    stack.append(nb)
        seen |= comp
        if len(comp) > len(best):
            best = comp
    return best

# --- In main(): ---
    adjacency = build_adjacency_list(V, E)
    comp = largest_component_vertices(adjacency)
    V = comp
    E = {(u, v) for (u, v) in E if u in comp}   # both endpoints are in the same component
    adjacency = build_adjacency_list(V, E)

# Answer: A connected graph changes nothing. Otherwise, cross-component
#         pairs disappear; they had JC = 0 and Katz = 0 anyway, so only
#         the zero tail and |U - E| change.


---------------------------------------------------------------------
Q39. Bitset Jaccard
    Touch: calculate_all_jaccard_scores
    Task: Represent each neighbor set as a Python int bitmask over compact
          vertex positions, and compute intersection and union sizes with
          bit operations and bit counting. Do not use set operations
          inside the pair loop.
    Think: What Python version does int.bit_count need, and what is the
           fallback?
---------------------------------------------------------------------

def calculate_all_jaccard_scores(adjacency, candidate_edges):
    index = {v: i for i, v in enumerate(sorted(adjacency))}
    mask = {}
    for v, nbrs in adjacency.items():
        m = 0
        for w in nbrs:
            m |= 1 << index[w]
        mask[v] = m

    scores = {}
    for (u, v) in candidate_edges:
        a, b = mask[u], mask[v]
        union = (a | b).bit_count()
        scores[(u, v)] = (a & b).bit_count() / union if union else 0.0
    return scores

# Answer: int.bit_count needs Python 3.10+. Older versions:
#         bin(x).count("1"). The mask is built once per vertex, then each
#         pair costs two big-int operations of about n/64 machine words.


---------------------------------------------------------------------
Q40. Convergent Katz with adaptive length
    Touch: calculate_katz_for_source, calculate_all_katz_scores, BETA
    Task: Drop the fixed upper length 6. Use beta = 0.005 and keep adding
          longer walk lengths until the largest possible contribution at
          that length, beta^l * max walk count, drops below 1e-12. Refuse
          to run if convergence is not guaranteed.
    Think: Why does the original code truncate at l = 6 instead of summing
           the full series? What simple sufficient condition guarantees
           convergence?
---------------------------------------------------------------------

BETA = 0.005
EPS = 1e-12


def calculate_katz_for_source(adjacency, source, beta, min_length, max_length=None):
    scores = defaultdict(float)
    current = {source: 1}
    length = 0
    while True:
        nxt = defaultdict(int)
        for node, ways in current.items():
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways
        current = nxt
        length += 1
        if length >= min_length:
            weight = beta ** length
            for v, ways in current.items():
                scores[v] += weight * ways
            if weight * max(current.values(), default=0) < EPS:
                break
    return scores


def calculate_all_katz_scores(adjacency, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH, max_length=None):
    max_degree = max(len(nbrs) for nbrs in adjacency.values())
    if beta * max_degree >= 1:
        raise ValueError("beta too large: the Katz series may not converge")
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(adjacency, source, beta, min_length)
        for v, score in per_source.items():
            if v > source:
                scores[(source, v)] = score
    return scores

# Answer: The series converges only if beta * (largest eigenvalue of A) <
#         1. With beta = 0.1 and degrees around 36 it diverges, hence the
#         truncation. Since the largest eigenvalue is at most the maximum
#         degree, beta * max_degree < 1 is a simple sufficient test.


---------------------------------------------------------------------
Q41. Katz over shortest paths only
    Touch: calculate_katz_for_source
    Task: Count only SHORTEST paths: a pair at distance d (min_length <= d
          <= max_length) scores beta^d * (number of shortest paths between
          them). Pairs outside that distance range score 0. Use a BFS that
          counts shortest paths.
    Think: What does the score of a distance-2 pair reduce to? What does
           this do to the ranking in a dense graph?
---------------------------------------------------------------------

def calculate_katz_for_source(adjacency, source, beta, min_length, max_length):
    dist = {source: 0}
    sigma = {source: 1}
    frontier = [source]
    scores = {}
    for d in range(1, max_length + 1):
        nxt = []
        for node in frontier:
            for nb in adjacency[node]:
                if nb not in dist:
                    dist[nb] = d
                    sigma[nb] = 0
                    nxt.append(nb)
                if dist[nb] == d:
                    sigma[nb] += sigma[node]
        frontier = nxt
        if d >= min_length:
            for v in frontier:
                scores[v] = (beta ** d) * sigma[v]
        if not frontier:
            break
    return scores

# Answer: For d = 2 the number of shortest paths is the number of common
#         neighbors, so the score is beta^2 * |common neighbors|. In a
#         dense graph nearly all non-adjacent pairs are at distance 2, so
#         Katz degenerates into a common-neighbor count.


---------------------------------------------------------------------
Q42. Inverted-index Jaccard
    Touch: calculate_all_jaccard_scores
    Task: Do not intersect sets pair by pair. For every vertex w, add 1 to
          a counter of each pair of w's neighbors (this builds all
          intersection sizes at once). Get the union size as d(u) + d(v) -
          intersection. Pairs not in the counter have intersection 0.
    Think: What is the cost compared with the pairwise version?
---------------------------------------------------------------------

def calculate_all_jaccard_scores(adjacency, candidate_edges):
    common = defaultdict(int)
    for w, nbrs in adjacency.items():
        nl = sorted(nbrs)
        for a in range(len(nl)):
            for b in range(a + 1, len(nl)):
                common[(nl[a], nl[b])] += 1

    scores = {}
    for (u, v) in candidate_edges:
        inter = common.get((u, v), 0)
        union = len(adjacency[u]) + len(adjacency[v]) - inter
        scores[(u, v)] = inter / union if union else 0.0
    return scores

# Answer: The index costs sum over w of d(w)^2 (about 424,000 steps here)
#         and each pair then costs O(1). The pairwise version costs O(d1 +
#         d2) per pair over about 47,000 pairs.


---------------------------------------------------------------------
Q43. Symmetric-normalized walks
    Touch: _propagate_walk_counts
    Task: Propagate with the symmetric normalized adjacency D^(-1/2) A
          D^(-1/2): moving from node to neighbor multiplies the mass by 1
          / sqrt(d(node) * d(neighbor)). Keep l = 2..6 and beta = 0.1.
    Think: Is the pair score symmetric, so that the "v > source" shortcut
           stays valid? What happens to the scale of the scores, and does
           beta = 0.1 still make the series safe?
---------------------------------------------------------------------

from math import sqrt


def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1.0}
    for length in range(1, max_length + 1):
        nxt = defaultdict(float)
        for node, x in current.items():
            dn = len(adjacency[node])
            for neighbor in adjacency[node]:
                nxt[neighbor] += x / sqrt(dn * len(adjacency[neighbor]))
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length

# Answer: The matrix is symmetric, so S^l[u][v] = S^l[v][u] and the
#         shortcut stays valid. Its largest eigenvalue is 1, so the series
#         converges for any beta < 1 and scores are tiny compared with
#         raw-count Katz.


---------------------------------------------------------------------
Q44. Horner evaluation of Katz
    Touch: calculate_katz_for_source
    Task: Evaluate sum over l = m..M of beta^l A^l e_s with Horner's
          scheme: first r = sum over j = 0..M-m of (beta A)^j e_s using r
          <- e_s + beta * A r repeated M-m times, then multiply by A
          exactly m times and by beta^m. Only one vector is alive at any
          time.
    Think: How many multiplications by A are performed in total, and how
           does this compare with the original?
---------------------------------------------------------------------

def _apply_A(adjacency, vec):
    out = defaultdict(float)
    for node, x in vec.items():
        for neighbor in adjacency[node]:
            out[neighbor] += x
    return out


def calculate_katz_for_source(adjacency, source, beta, min_length, max_length):
    e = {source: 1.0}
    r = dict(e)
    for _ in range(max_length - min_length):
        ar = _apply_A(adjacency, r)
        r = dict(e)
        for v, x in ar.items():
            r[v] = r.get(v, 0.0) + beta * x
    for _ in range(min_length):
        r = _apply_A(adjacency, r)
    scale = beta ** min_length
    return {v: scale * x for v, x in r.items()}

# Answer: (M - m) + m = M = 6 multiplications by A, the same as the
#         original, but with one live vector and no per-length storage.
#         Results agree up to floating-point rounding.


---------------------------------------------------------------------
Q45. Walk counting over the edge list
    Touch: _propagate_walk_counts, calculate_katz_for_source, calculate_all_katz_scores, main
    Task: Replace the adjacency-list propagation by one that loops over
          the undirected edge list: for each edge (a, b), mass at a flows
          to b and mass at b flows to a. These functions take edge_list
          instead of adjacency.
    Think: How does the cost per level compare with the adjacency version,
           level by level?
---------------------------------------------------------------------

def _propagate_walk_counts(edge_list, source, max_length):
    counts_by_length = {}
    current = {source: 1}
    for length in range(1, max_length + 1):
        nxt = defaultdict(int)
        for (a, b) in edge_list:
            if a in current:
                nxt[b] += current[a]
            if b in current:
                nxt[a] += current[b]
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length


def calculate_katz_for_source(edge_list, source, beta, min_length, max_length):
    counts_by_length = _propagate_walk_counts(edge_list, source, max_length)
    katz_scores = defaultdict(float)
    for length in range(min_length, max_length + 1):
        weight = beta ** length
        for v, num_walks in counts_by_length.get(length, {}).items():
            katz_scores[v] += weight * num_walks
    return katz_scores


def calculate_all_katz_scores(edge_list, V, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(
            edge_list, source, beta, min_length, max_length)
        for v, score in per_source.items():
            if v > source:
                scores[(source, v)] = score
    return scores

# --- In main(): ---
    all_katz_scores = calculate_all_katz_scores(sorted(E), V)

# Answer: Every level costs O(|E|) no matter how small the frontier is, so
#         the first levels (frontier of one vertex, then d vertices) are
#         wasteful. Once the frontier covers most vertices, the cost is
#         about the same as the adjacency version.


---------------------------------------------------------------------
Q46. Simple paths up to length 4, iterative DFS
    Touch: MAX_PATH_LENGTH, _propagate_walk_counts (replace), its two callers
    Task: Count simple paths (no repeated vertex) instead of walks, with l
          = 2..4. Use an explicit stack (an iterator per level) instead of
          recursion, and keep a set of vertices currently on the path.
    Think: Why can the walk DP not be reused? Estimate the number of steps
           per source on this graph.
---------------------------------------------------------------------

MAX_PATH_LENGTH = 4


def _enumerate_simple_path_counts(adjacency, source, max_length):
    counts = {l: defaultdict(int) for l in range(1, max_length + 1)}
    path = [source]
    on_path = {source}
    stack = [iter(adjacency[source])]
    while stack:
        try:
            nb = next(stack[-1])
        except StopIteration:
            stack.pop()
            on_path.discard(path.pop())
            continue
        if nb in on_path:
            continue
        length = len(path)                  # edges used after stepping to nb
        counts[length][nb] += 1
        if length < max_length:
            path.append(nb)
            on_path.add(nb)
            stack.append(iter(adjacency[nb]))
    return {l: dict(c) for l, c in counts.items()}

# Answer: Callers (count_paths, calculate_katz_for_source) must call this
#         function instead of _propagate_walk_counts. The DP is invalid
#         because the count depends on the whole path, not just the
#         current vertex. About d^4 steps per source: 36^4 is roughly 1.7
#         million, times 327 sources is about 5.5e8 steps, so expect a
#         very long run in pure Python.


---------------------------------------------------------------------
Q47. Fused single-pass main
    Touch: main
    Task: Restructure main so there is one loop over sources. For each
          source compute its Katz vector once, then for each candidate
          (source, v) with v > source compute JC too. Keep only the top k
          of each score with heaps. No score dicts, no candidate list.
    Think: How does memory change, and why can the tie order in the output
           differ from the original?
---------------------------------------------------------------------

import heapq


def main(dataset_path=DATASET_FILE, k=DEFAULT_K,
         jaccard_out=JACCARD_OUTPUT_FILE, katz_out=KATZ_OUTPUT_FILE):
    V, E = load_graph(dataset_path)
    adjacency = build_adjacency_list(V, E)
    nodes = sorted(V)
    heap_jc, heap_ks = [], []

    def offer(heap, score, u, v):
        entry = (score, -u, -v)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)

    for idx, source in enumerate(nodes):
        katz = calculate_katz_for_source(
            adjacency, source, BETA, MIN_PATH_LENGTH, MAX_PATH_LENGTH)
        for v in nodes[idx + 1:]:
            if (source, v) in E:
                continue
            offer(heap_jc, calculate_jaccard(adjacency, source, v), source, v)
            offer(heap_ks, katz.get(v, 0.0), source, v)

    def finish(heap):
        return [((-a, -b), s) for s, a, b in sorted(heap, reverse=True)]

    ranked_jaccard = finish(heap_jc)
    ranked_katz = finish(heap_ks)
    write_results(ranked_jaccard, jaccard_out, "JC")
    write_results(ranked_katz, katz_out, "KS_beta")
    return ranked_jaccard, ranked_katz

# Answer: Memory drops from two dicts of about 47,000 entries plus a
#         candidate list to O(n + k). Scores are identical to the
#         original, but ties are now broken by smaller v1, then smaller
#         v2, which can differ from the original dictionary-order tie
#         order.


---------------------------------------------------------------------
Q48. Candidates grouped by source
    Touch: generate_nonexistent_edges, calculate_all_jaccard_scores, calculate_all_katz_scores, main
    Task: Make generate_nonexistent_edges return a dict {u: [v, ...]}
          (only v > u, only non-edges). Both scorers consume this dict.
          calculate_all_katz_scores must return scores for candidates
          only, so main no longer needs the filter or the zero-fill.
    Think: Which lines of main disappear, and why is grouping by source
           natural for Katz?
---------------------------------------------------------------------

def generate_nonexistent_edges(V, E, adjacency):
    nodes = sorted(V)
    candidates = {}
    for a, u in enumerate(nodes):
        candidates[u] = [v for v in nodes[a + 1:] if v not in adjacency[u]]
    return candidates


def calculate_all_jaccard_scores(adjacency, candidates):
    return {(u, v): calculate_jaccard(adjacency, u, v)
            for u, vs in candidates.items() for v in vs}


def calculate_all_katz_scores(adjacency, candidates, beta=BETA,
                              min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    scores = {}
    for source, targets in candidates.items():
        per_source = calculate_katz_for_source(
            adjacency, source, beta, min_length, max_length)
        for v in targets:
            scores[(source, v)] = per_source.get(v, 0.0)
    return scores

# --- In main(): ---
    candidates = generate_nonexistent_edges(V, E, adjacency)
    print(f"|U - E| (nonexistent edges) = {sum(len(vs) for vs in candidates.values())}")
    jaccard_scores = calculate_all_jaccard_scores(adjacency, candidates)
    katz_scores = calculate_all_katz_scores(adjacency, candidates)

# Answer: nonexistent_set, the dict-comprehension filter and the
#         setdefault loop all disappear. Katz is computed per source, so
#         each source's vector is used right away for its own targets.


---------------------------------------------------------------------
Q49. Adamic-Adar-weighted walks
    Touch: _propagate_walk_counts
    Task: Every INTERMEDIATE vertex z of a walk multiplies its weight by 1
          / ln(max(d(z), 2)). The start and the end vertex are not
          weighted. Keep l = 2..6 and beta = 0.1.
    Think: Is the pair score still symmetric? Why max(d, 2)?
---------------------------------------------------------------------

from math import log


def _propagate_walk_counts(adjacency, source, max_length):
    counts_by_length = {}
    current = {source: 1.0}
    for length in range(1, max_length + 1):
        nxt = defaultdict(float)
        for node, ways in current.items():
            if length == 1:
                factor = 1.0                     # leaving the start vertex
            else:
                factor = 1.0 / log(max(len(adjacency[node]), 2))   # leaving an intermediate vertex
            for neighbor in adjacency[node]:
                nxt[neighbor] += ways * factor
        current = dict(nxt)
        counts_by_length[length] = current
    return counts_by_length

# Answer: Yes. Only intermediates are weighted, and reversing a walk keeps
#         the same intermediates, so the weight is the same: S(u, v) =
#         S(v, u). max(d, 2) avoids ln(1) = 0 (division by zero) for
#         degree-1 intermediates.


---------------------------------------------------------------------
Q50. Exact integer Katz
    Touch: calculate_katz_for_source, calculate_all_katz_scores, main
    Task: Use beta = 1/10 exactly. Compute scores as Python ints scaled by
          10^MAX_PATH_LENGTH (weight of length l is 10^(MAX-l)). Rank the
          ints, and divide by the scale only when writing the result.
    Think: Why are ties exact now? What is the largest value the ints can
           reach, and is that a problem?
---------------------------------------------------------------------

BETA_NUM, BETA_DEN = 1, 10                   # beta = 1/10 exactly
KATZ_SCALE = BETA_DEN ** MAX_PATH_LENGTH


def calculate_katz_for_source(adjacency, source, min_length, max_length):
    counts_by_length = _propagate_walk_counts(adjacency, source, max_length)
    scores = defaultdict(int)
    for length in range(min_length, max_length + 1):
        weight = BETA_NUM ** length * BETA_DEN ** (max_length - length)
        for v, walks in counts_by_length.get(length, {}).items():
            scores[v] += weight * walks
    return scores


def calculate_all_katz_scores(adjacency, V, min_length=MIN_PATH_LENGTH,
                              max_length=MAX_PATH_LENGTH):
    scores = {}
    for source in sorted(V):
        per_source = calculate_katz_for_source(
            adjacency, source, min_length, max_length)
        for v, s in per_source.items():
            if v > source:
                scores[(source, v)] = s
    return scores

# --- In main(): ---
    all_katz_scores = calculate_all_katz_scores(adjacency, V)          # ints
    katz_scores = {e: s for e, s in all_katz_scores.items() if e in nonexistent_set}
    for edge in nonexistent_edges:
        katz_scores.setdefault(edge, 0)                                 # int zero
    ranked_katz = [(e, s / KATZ_SCALE) for e, s in rank_edges(katz_scores, k=k)]

# Answer: Integer sums are exact, so equal scores compare equal with no
#         rounding noise. Python ints are unbounded, so size is never a
#         problem; the values are at most about 10^6 * (walk count). The
#         single division at the end gives the same decimals as the float
#         version.
