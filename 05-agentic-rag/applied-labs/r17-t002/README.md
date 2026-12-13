# Applied Lab R17-T002: Lexical Retriever Test Double & Local Simulation

> **Simulation / Test Double Notice:** This lab is a **lexical test double and local simulation — not a production vector search**. It uses only the Python standard library over a 3-document in-memory fixture (`FIXTURE_DOCUMENTS`). No embeddings, cloud search service (such as Azure AI Search), LLM, network call, or GPU is used, and no claims are made about real hardware, cloud services, or trained-model performance.

## Connection to Lesson 05 (`05-agentic-rag/README.md`)

[Lesson 05](../../README.md) explains how Agentic RAG evaluates retrieved results, refines or rewrites failed queries, and produces grounded answers with cited sources. This lab isolates four deterministic retrieval behaviors using an in-memory lexical test double:

1. **Query Normalization (`tokenize`):** Lowercases text and extracts `[a-z0-9]+` tokens so punctuation and case differences (`"RED, Apple!"`) match consistently.
2. **Retrieval Ranking (`search`):** Scores documents by unique token overlap (`len(query_tokens & doc_tokens)`) and orders results deterministically by `(-score, doc_id)`.
3. **Empty Results (`[]`):** Signals zero lexical evidence (`"ocean"`, `""`, `"   "`, `"?!."`) cleanly so an upstream agent loop can abstain or rewrite the query rather than hallucinate.
4. **Document-ID Citations (`RetrievalHit.doc_id`):** Every hit carries its source `doc_id` (`"A"`, `"B"`, `"C"`), `text`, and overlap `score`.

### Where These Simplifications Stop

- **No dense embeddings or vector index:** Matching is exact token intersection, not approximate nearest-neighbor search over semantic vectors.
- **No synonym or semantic matching:** Queries like `"crimson fruit"` return `[]` even though `"red apple"` is conceptually related.
- **No TF-IDF or BM25 weighting:** Repeated words in a document or query count once (`set` intersection), and document length is ignored.
- **No document chunking or external store:** Documents are short single strings held in memory.

## Fixture (`FIXTURE_DOCUMENTS`)

- `"A"`: `"red apple"`
- `"B"`: `"green apple"`
- `"C"`: `"blue sky"`

## Smallest Valid, Boundary, and Invalid Fixture Breakdown

| Category | Input | Expected Result | Behavior Verified |
|---|---|---|---|
| **Smallest valid** | `"sky"` | `[('C', 1)]` | Single-token match with citation `"C"` |
| **Smallest valid** | `"red"` | `[('A', 1)]` | Single-token match with citation `"A"` |
| **Core ranking** | `"red apple"` | `[('A', 2), ('B', 1)]` | Higher overlap ranks `"A"` (`2`) ahead of `"B"` (`1`) |
| **Boundary: tie-break** | `"apple"` | `[('A', 1), ('B', 1)]` | Equal overlap (`1`) resolves deterministically `"A"` before `"B"` |
| **Boundary: zero overlap** | `"ocean"` | `[]` | Score `0` is excluded (`score >= 1` cutoff) |
| **Boundary: empty / whitespace / punctuation** | `""`, `"   "`, `"?!."` | `[]` | Valid `str` with zero alphanumeric tokens returns `[]` |
| **Boundary: case & punctuation** | `"RED, Apple!"` | `[('A', 2), ('B', 1)]` | Normalization matches lowercase index tokens |
| **Invalid query type** | `None`, `123` | `TypeError` | Non-string query fails fast |
| **Invalid document corpus** | `{}`, `{"": "red apple"}`, `{"A": 123}` | `ValueError` / `TypeError` | Empty mapping, blank ID, or non-string text rejected |

### Exact Boundary Decisions

1. **Inclusion cutoff (`score >= 1`):** Documents with zero shared tokens (such as `"ocean"` against all documents, or `"C"` against `"red apple"`) have `score == 0` and are excluded so non-matching documents are never returned as weak citations.
2. **Tie-break rule (`(-score, doc_id)`):** When multiple documents share the same overlap count (e.g., `"apple"` matches `"A"` and `"B"` with `score == 1`), sorting by ascending `doc_id` guarantees deterministic ordering across runs.
3. **Empty-token string vs. invalid type boundary:** `""`, `"   "`, and `"?!."` are valid `str` inputs that tokenize to `set()` and return `[]` for safe RAG abstention or query rewriting. In contrast, `None` and `123` are invalid types that raise `TypeError` immediately rather than silently coercing `str(None) -> "none"`.

## Invocation Commands & Expected Outputs

Run all commands from the repository root:

### 1. Run the CLI simulation (`example.py`)

```bash
python3 05-agentic-rag/applied-labs/r17-t002/example.py
```

Expected stdout (exit code `0`):

```text
R17-T002 Lexical Test Double & Local Simulation (not production vector search; stdlib only)
[smallest_valid] query='sky' -> [('C', 1)]
[core_ranking] query='red apple' -> [('A', 2), ('B', 1)]
[tie_boundary] query='apple' -> [('A', 1), ('B', 1)]
[zero_overlap] query='ocean' -> []
[empty_token_boundary] query='   ' -> []
[invalid_query] query=None -> TypeError(Query must be a str.)
```

### 2. Run the unit test suite (`test_example.py`)

```bash
python3 -m unittest discover -s 05-agentic-rag/applied-labs/r17-t002 -p "test_*.py" -v
```

Expected: 9 tests pass (`OK`), exit code `0`.

### 3. Run the applied check script (`check_applied.py`)

```bash
python3 05-agentic-rag/applied-labs/r17-t002/check_applied.py
```

Expected stdout (exit code `0`):

```text
[PASS] smallest valid ('sky'): [('C', 1)]
[PASS] core ranking ('red apple'): [('A', 2), ('B', 1)]
[PASS] tie-break ('apple'): [('A', 1), ('B', 1)]
[PASS] zero-overlap ('ocean'): []
[PASS] empty-token boundary ('', '   ', '?!.'): []
[PASS] invalid query type (None): raised TypeError
```
