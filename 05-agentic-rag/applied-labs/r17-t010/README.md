# Applied Lab R17-T010: Deterministic Lexical Retriever Test Double

> **Scope Note:** This lab is a **lexical test double and a simulation** operating locally over a fixed in-memory corpus (`A="red apple"`, `B="green apple"`, `C="blue sky"`). It complements [Lesson 05: Agentic RAG](../../README.md) as a deterministic unit-level test double and is **not** a production vector search, hybrid Azure AI Search index, or embedding-based RAG pipeline.

## Lesson Tie-In & Files

In [Lesson 05](../../README.md), an agentic RAG workflow relies on a retrieval step to supply grounded citations and handle empty or ambiguous results cleanly before generating an answer. This lab isolates that retrieval contract into a pure standard-library Python simulation:

- `example.py`: Standard-library-only `LexicalRetrieverDouble`, `RetrievalHit`, `tokenize`, and `FIXTURE_DOCUMENTS`.
- `test_example.py`: `unittest` suite covering normal queries, tie-breaking, unmatched queries, blank/punctuation boundaries, case normalization, and fresh-process CLI output.
- `check_applied.py`: Executable applied verification script verifying Q1, Q2, and Q3 assertions.

## Design Mechanics

- **Query Normalization (`tokenize`)**: Extracts lowercase alphanumeric tokens via `re.findall(r"[a-z0-9]+", text.lower())` and deduplicates them into a `set[str]`. Case and punctuation differences (e.g., `"GREEN Apple"` or `"BLUE Sky"`) normalize consistently.
- **Scoring & Tie-Breaking (`search`)**: Scores each fixture document by token set intersection size (`len(query_tokens & doc_tokens)`), excludes documents with score `0`, and sorts hits by `(-score, doc_id)` so highest overlap comes first and ties break deterministically by ascending `doc_id` (e.g., `"apple"` -> `[("A", 1), ("B", 1)]`).
- **Empty-Result Boundary Handling**: Queries with no alphanumeric tokens (`""`, `"   "`, `"!!!"`, `"?!."`) or zero token overlap (`"ocean"`) return `[]` instead of raising an exception or returning fabricated low-confidence hits.
- **Citations**: Each `RetrievalHit(doc_id, text, score)` carries the exact fixture `doc_id` (`"A"`, `"B"`, or `"C"`) alongside the verbatim document `text` for grounded attribution.
- **Where Simplifications Stop**: Because scoring relies strictly on exact token set intersection, it does not model term frequency (TF-IDF/BM25), phrase order, stemming/lemmatization, synonyms, semantic similarity (vector embeddings), or external Azure AI Search / LLM answer synthesis.

## Applied Questions

### 1. Question 1 — Predict an output
- **Question:** Given `FIXTURE_DOCUMENTS` (`A="red apple"`, `B="green apple"`, `C="blue sky"`), what ranked `(doc_id, score)` list does `LexicalRetrieverDouble().search("GREEN Apple")` return?
- **Answer:** `[("B", 2), ("A", 1)]`
- **Rationale:** `tokenize("GREEN Apple")` lowercases the query to `{"green", "apple"}`. Document `B` shares both tokens (score `2`), document `A` shares `"apple"` (score `1`), and document `C` shares `0` tokens so it is excluded. Results sort by descending score, then ascending `doc_id`.
- **Verified by:** [`check_applied.py`](./check_applied.py) — **Q1 check** (`assert q1_actual == q1_expected`, where `q1_expected = [("B", 2), ("A", 1)]`, lines 24–27).

### 2. Question 2 — Diagnose a failure
- **Question:** Why does `LexicalRetrieverDouble().search("ocean")` return `[]` even though `"blue sky"` is in the fixture?
- **Answer:** Zero exact token overlap (`[]`).
- **Rationale:** `tokenize("ocean")` produces `{"ocean"}`, which has an empty intersection with `A`, `B`, and `C`. Because this is a lexical test double with no embeddings, synonyms, or semantic similarity model, conceptually related words do not match.
- **Verified by:** [`check_applied.py`](./check_applied.py) — **Q2 check** (`assert q2_actual == q2_expected`, where `q2_expected = []`, lines 29–32).

### 3. Question 3 — Choose a boundary policy
- **Question:** How should the retriever handle empty, whitespace-only, or punctuation-only queries (`""`, `"   "`, `"?!."`)—return `[]`, return a default document, or raise an exception?
- **Answer:** Return `[]` deterministically.
- **Rationale:** Returning `[]` avoids fabricating a false-positive citation and avoids crashing the agent pipeline, allowing an upstream agentic RAG loop to detect zero hits and either rewrite the query or abstain.
- **Verified by:** [`check_applied.py`](./check_applied.py) — **Q3 check** (loops over `("", "   ", "?!.")` and asserts `actual == []`, lines 34–39).

## Verification Commands

Run all commands from the repository root:

```bash
python3 05-agentic-rag/applied-labs/r17-t010/example.py
```

Expected output:

```text
query='red apple' -> [('A', 2), ('B', 1)]
query='ocean' -> []
```

```bash
python3 -m unittest discover -s 05-agentic-rag/applied-labs/r17-t010 -p "test_*.py" -v
```

Expected output (6 tests passing, exit code `0`):

```text
test_blank_and_punctuation_queries (test_example.LexicalRetrieverDoubleTests.test_blank_and_punctuation_queries) ... ok
test_case_normalization (test_example.LexicalRetrieverDoubleTests.test_case_normalization) ... ok
test_cli_execution_fresh_process (test_example.LexicalRetrieverDoubleTests.test_cli_execution_fresh_process) ... ok
test_normal_query (test_example.LexicalRetrieverDoubleTests.test_normal_query) ... ok
test_tie_break_query (test_example.LexicalRetrieverDoubleTests.test_tie_break_query) ... ok
test_unmatched_query (test_example.LexicalRetrieverDoubleTests.test_unmatched_query) ... ok

----------------------------------------------------------------------
Ran 6 tests in ...s

OK
```

```bash
python3 05-agentic-rag/applied-labs/r17-t010/check_applied.py
```

Expected output (3 `[PASS]` lines, exit code `0`):

```text
[PASS] Q1 (Predict output): 'GREEN Apple' -> [('B', 2), ('A', 1)]
[PASS] Q2 (Diagnose zero-overlap miss): 'ocean' -> []
[PASS] Q3 (Boundary policy): '', '   ', '?!.' -> []
```
