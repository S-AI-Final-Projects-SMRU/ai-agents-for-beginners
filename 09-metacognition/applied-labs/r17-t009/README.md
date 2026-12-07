# Applied Lab R17-T009: Metacognitive Confidence & Evidence Threshold Routing

> **Simulation / Mock Notice:** This lab is a **local deterministic simulation/mock** built solely with the Python standard library over synthetic scalar fixtures (`FIXTURE_CASES`). It does not call any language model, embedding service, GPU, or external API, and makes **no claims** about real-world model accuracy, calibration, hardware performance, or cloud behavior.

## Connection to Lesson 09 (`09-metacognition/README.md`)

In [Lesson 09](../../README.md), metacognition enables an agent to monitor and regulate its own decision-making—checking whether its retrieved information is relevant and sufficient before committing to a final action or answer, and adapting or escalating when evidence is weak.

This lab isolates that gating step into a pure, deterministic function `route_result(confidence, evidence_count, min_confidence=0.8, min_evidence=2)`:
- **Decision threshold (`min_confidence`)**: Simulates whether the agent's self-assessed confidence meets the minimum bar to answer directly (`confidence >= min_confidence`).
- **Evidence sufficiency (`min_evidence`)**: Simulates whether enough supporting items were gathered (`evidence_count >= min_evidence`) before trusting the answer.
- **Uncertainty fallback (`"review"`)**: When either condition fails, the simulated router withholds an automatic `"answer"` and routes the case to `"review"`.

### Where These Simplifications Stop

- **No real calibration**: `confidence` is an arbitrary scalar input in `[0.0, 1.0]`, not a calibrated probability from an actual model.
- **Count ≠ quality**: `evidence_count` measures only item quantity; it does not verify relevance, contradiction, or source trustworthiness (unlike full Corrective RAG evaluation).
- **Stateless single-step routing**: Real metacognitive agents iterate, re-query, or switch strategies after reflection; this mock evaluates one static threshold check per case.
- **No cost/latency model**: Trade-offs between human review load and error risk are shown purely as routing proportions over 6 synthetic cases.

## Synthetic Fixtures (`FIXTURE_CASES`)

| Case ID | `confidence` | `evidence_count` | Default Route `(0.8, 2)` | Rationale |
|---|---:|---:|---|---|
| `C1` | `0.95` | `3` | `answer` | High confidence and ample evidence |
| `C2` | `0.85` | `2` | `answer` | Meets both default thresholds |
| `C3` | `0.80` | `2` | `answer` | Exact boundary match on both thresholds |
| `C4` | `0.79` | `2` | `review` | Just below `min_confidence=0.8` |
| `C5` | `0.90` | `1` | `review` | High confidence but insufficient evidence (`1 < 2`) |
| `C6` | `0.65` | `1` | `review` | Below both default thresholds |

## 3-Configuration Comparison

Running `compare_configurations(FIXTURE_CASES)` evaluates three threshold settings across the 6 synthetic cases:

| Configuration | `(min_confidence, min_evidence)` | Contract Correctness | `answer_count` (`answer_rate`) | `review_count` (`review_rate`) | Observed Trade-off |
|---|---|---|---|---|---|
| `permissive` | `(0.6, 1)` | 6/6 match contract | `6/6` (`100.0%`) | `0/6` (`0.0%`) | Maximum auto-answering; routes weak `C4`–`C6` without review |
| `default` | `(0.8, 2)` | 6/6 match contract | `3/6` (`50.0%`) | `3/6` (`50.0%`) | Balanced split; gates low-confidence (`C4`, `C6`) and single-evidence (`C5`) cases |
| `strict` | `(0.9, 3)` | 6/6 match contract | `1/6` (`16.7%`) | `5/6` (`83.3%`) | Conservative routing; only `C1` passes, shifting most cases to review |

## Invocation Commands

Run from the repository root:

```bash
python3 09-metacognition/applied-labs/r17-t009/example.py
python3 -m unittest discover -s 09-metacognition/applied-labs/r17-t009 -p "test_*.py" -v
python3 09-metacognition/applied-labs/r17-t009/check_applied.py
```

## Expected Outputs

`python3 09-metacognition/applied-labs/r17-t009/example.py`:

```text
SIMULATION NOTICE: Deterministic local mock over synthetic scalar fixtures.

Default Threshold Routing Cases (min_confidence=0.8, min_evidence=2):
  C1: confidence=0.95, evidence_count=3 -> answer
  C2: confidence=0.85, evidence_count=2 -> answer
  C3: confidence=0.80, evidence_count=2 -> answer
  C4: confidence=0.79, evidence_count=2 -> review
  C5: confidence=0.90, evidence_count=1 -> review
  C6: confidence=0.65, evidence_count=1 -> review

3-Configuration Comparison Summary:
  permissive (min_conf=0.6, min_evid=1): answer=6/6 (100.0%), review=0/6 (0.0%)
  default    (min_conf=0.8, min_evid=2): answer=3/6 (50.0%), review=3/6 (50.0%)
  strict     (min_conf=0.9, min_evid=3): answer=1/6 (16.7%), review=5/6 (83.3%)
```

`python3 09-metacognition/applied-labs/r17-t009/check_applied.py`:

```text
[PASS] Default thresholds match contract (0.8, 2)
[PASS] Normal and exact boundary cases route to 'answer'
[PASS] Low-confidence and insufficient-evidence boundaries route to 'review'
[PASS] Invalid scalar inputs raise ValueError
[PASS] 3-configuration comparison and monotonic trade-off verified
```
