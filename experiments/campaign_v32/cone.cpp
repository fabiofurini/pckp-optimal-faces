// For each active node, sum val over its cone (the node and everything it requires,
// staying inside active nodes); flag the node when the sum exceeds thr.  Nodes are
// processed predecessors-first: a node that requires a flagged node is flagged at once.
#include <cstdint>
#include <vector>
#include <deque>
extern "C" int cone_test(int64_t n, const int64_t* ptr, const int64_t* idx, const double* val,
                         double thr, const uint8_t* active, uint8_t* out, int64_t* visits) {
    // Kahn order on the requires-graph restricted to active nodes: requirements first
    std::vector<int64_t> indeg(n, 0), order; order.reserve(n);
    std::vector<std::vector<int64_t>> succ(n);
    for (int64_t u = 0; u < n; ++u) if (active[u])
        for (int64_t k = ptr[u]; k < ptr[u+1]; ++k) { int64_t v = idx[k]; if (active[v]) { indeg[u]++; succ[v].push_back(u); } }
    std::deque<int64_t> q;
    for (int64_t u = 0; u < n; ++u) if (active[u] && indeg[u] == 0) q.push_back(u);
    while (!q.empty()) { int64_t u = q.front(); q.pop_front(); order.push_back(u);
        for (int64_t s : succ[u]) if (--indeg[s] == 0) q.push_back(s); }
    std::vector<int64_t> stamp(n, -1), stack; *visits = 0;
    for (int64_t t = 0; t < (int64_t)order.size(); ++t) {
        int64_t i = order[t]; bool flag = false;
        for (int64_t k = ptr[i]; k < ptr[i+1]; ++k) { int64_t v = idx[k]; if (active[v] && out[v]) { flag = true; break; } }
        if (!flag) {
            double s = 0; stack.clear(); stack.push_back(i); stamp[i] = t;
            while (!stack.empty()) { int64_t u = stack.back(); stack.pop_back(); s += val[u]; ++*visits;
                if (s > thr) { flag = true; break; }
                for (int64_t k = ptr[u]; k < ptr[u+1]; ++k) { int64_t v = idx[k];
                    if (active[v] && stamp[v] != t) { stamp[v] = t; stack.push_back(v); } } }
        }
        out[i] = flag ? 1 : 0;
    }
    return (int)order.size();
}
