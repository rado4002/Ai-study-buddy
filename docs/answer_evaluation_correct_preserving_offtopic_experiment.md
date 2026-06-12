# Correct-Preserving OFF_TOPIC Arbitration Experiment

## Purpose

Step 24 tested whether the useful `OFF_TOPIC` improvements from Step 23 could be reused without sacrificing `CORRECT` performance.

No UI, quiz, correction, prompts, LLM, RAG, database, dataset rows, training, lexical baseline, semantic baseline, or user-facing workflow changed.

## Why Step 24 Was Needed

Step 23 showed a clear tradeoff:

```text
false OFF_TOPIC related answers: 48 -> 13-14
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21 -> 4
PARTIALLY_CORRECT -> OFF_TOPIC: 14 -> 3
CORRECT F1: 0.533 -> 0.483
```

The OFF_TOPIC boundary ideas were useful, but they moved some correct-answer evidence into weaker labels. Because every Step 23 candidate fell below the `CORRECT F1 >= 0.50` hard gate, no candidate was promoted.

## Delta Analysis

Script:

```text
training/answer_evaluation/analyze_offtopic_candidate_regressions.py
```

Outputs:

```text
training/answer_evaluation/analysis/offtopic_candidate_delta_analysis.csv
training/answer_evaluation/analysis/offtopic_rescued_related_answers.csv
training/answer_evaluation/analysis/offtopic_correct_regressions.csv
training/answer_evaluation/analysis/offtopic_candidate_tradeoff_summary.csv
```

Delta summary from this run:

```text
candidate,changed_rows,improvements,regressions,changed_errors,offtopic_rescue_tradeoffs,rescued_related_answers,correct_regressions
off_topic_combined_guard_v2,66,5,30,29,2,4,5
off_topic_concept_overlap_guard_v2,48,8,19,0,21,29,5
off_topic_related_fallback_incorrect_v2,48,8,19,0,21,29,5
off_topic_semantic_margin_guard_v2,84,9,42,0,33,42,5
off_topic_strict_unrelated_v2,48,8,19,0,21,29,5
```

What candidates rescued:

- They reduced false `OFF_TOPIC` decisions by moving related weak answers to `INCORRECT`, `PARTIALLY_CORRECT`, or `MISSING_KEY_CONCEPT`.
- The best fallback-compatible Step 23 candidates rescued 29 related answers from false `OFF_TOPIC` in this run.

What candidates broke:

- The Step 23 candidate structure did not preserve all current correct paths before applying relaxed off-topic arbitration.
- Several candidates introduced 5 direct regressions where the current default was `CORRECT` and the candidate was not.
- Many rescued rows became changed errors rather than true fixes.

## Candidate Policies Tested

Script:

```text
training/answer_evaluation/compare_correct_preserving_offtopic_policies.py
```

Candidates:

```text
current_best_control
best_offtopic_candidate_replay
correct_guard_then_offtopic_relaxation
semantic_correct_margin_guard
concept_supported_correct_guard
correct_preserving_offtopic_combined
```

The Step 24 candidates explicitly tested:

- protecting high-confidence correct evidence before OFF_TOPIC relaxation
- preserving high-confidence misconception detection
- relaxing OFF_TOPIC only for weak-but-related answers
- sending weak related answers to `INCORRECT` instead of `OFF_TOPIC`
- preventing relaxed OFF_TOPIC logic from overriding strong correct evidence

## Comparison Table

This environment could not load the local semantic model because `sentence_transformers` failed while importing `httpx.HTTPError`. These metrics are fallback-only and should not be treated as a replacement for the documented semantic-enabled baseline.

```text
candidate,accuracy,total_errors,CORRECT_F1,MISSING_KEY_CONCEPT_F1,MISCONCEPTION_F1,OFF_TOPIC_recall,OFF_TOPIC_F1,false_OFF_TOPIC_related,CORRECT_regressions,CORRECT_downgraded,passes_hard_gates
current_best_control,0.463,129,0.222,0.122,0.947,0.925,0.622,42,0,35,false
best_offtopic_candidate_replay,0.417,140,0.000,0.119,0.947,0.575,0.605,13,5,40,false
correct_guard_then_offtopic_relaxation,0.438,135,0.222,0.122,0.947,0.575,0.605,13,0,35,false
semantic_correct_margin_guard,0.438,135,0.222,0.122,0.947,0.575,0.605,13,0,35,false
concept_supported_correct_guard,0.438,135,0.222,0.122,0.947,0.575,0.605,13,0,35,false
correct_preserving_offtopic_combined,0.392,146,0.222,0.122,0.947,1.000,0.465,92,0,35,false
```

Outputs:

```text
training/answer_evaluation/analysis/correct_preserving_offtopic_policy_comparison.csv
training/answer_evaluation/analysis/correct_preserving_offtopic_error_summary.csv
```

## Acceptance Gates

Hard gates:

```text
accuracy >= 0.504, or only a tiny justified drop
CORRECT F1 >= 0.50
MISCONCEPTION F1 >= 0.90
MISSING_KEY_CONCEPT F1 > 0.000
true OFF_TOPIC recall must not collapse
total errors <= 119
```

Gate result:

No Step 24 candidate passed all hard gates in this run.

The correct-preserving variants did remove direct `CORRECT` regressions relative to the replayed Step 23 candidate, but they still failed accuracy, total-error, `CORRECT F1`, and true `OFF_TOPIC` recall gates under fallback-only semantic availability.

## Winning Candidate

No new candidate was promoted.

The selected default remains:

```text
misconception_pattern_expansion_v2
```

Reason:

- No candidate passed all hard gates.
- This run lacked semantic embeddings, so candidate evidence is not strong enough to replace the documented semantic-enabled default.
- The correct-preserving variants improved direct `CORRECT` regression count from `5` to `0`, but they did not preserve enough total performance.

## Before And After Metrics

Semantic-enabled documented default before Step 24:

```text
accuracy: 0.504
CORRECT F1: 0.533
PARTIALLY_CORRECT F1: 0.214
MISSING_KEY_CONCEPT F1: 0.111
MISCONCEPTION F1: 0.947
INCORRECT F1: 0.432
OFF_TOPIC F1: 0.625
```

After Step 24:

```text
Default policy unchanged: misconception_pattern_expansion_v2
```

Because the default did not change, the semantic-enabled documented baseline remains the current baseline.

Fallback-only metrics observed on this machine after Step 24:

```text
accuracy: 0.463
CORRECT F1: 0.222
MISSING_KEY_CONCEPT F1: 0.122
MISCONCEPTION F1: 0.947
OFF_TOPIC F1: 0.622
```

These fallback-only metrics confirm the local environment issue; they are not evidence for changing the default.

## OFF_TOPIC Boundary Counts

Documented semantic-enabled default before Step 24:

```text
false OFF_TOPIC related answers: 48
MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
PARTIALLY_CORRECT -> OFF_TOPIC: 14
```

Fallback-only Step 24 run:

```text
current_best_control false OFF_TOPIC related answers: 42
correct-preserving variants false OFF_TOPIC related answers: 13
current_best_control MISSING_KEY_CONCEPT -> OFF_TOPIC: 21
correct-preserving variants MISSING_KEY_CONCEPT -> OFF_TOPIC: 9
current_best_control PARTIALLY_CORRECT -> OFF_TOPIC: 11
correct-preserving variants PARTIALLY_CORRECT -> OFF_TOPIC: 3
```

## Correct Regression Counts

Step 23 candidate replay:

```text
CORRECT regression count: 5
correct answers downgraded: 40
```

Step 24 correct-preserving variants:

```text
CORRECT regression count: 0
correct answers downgraded: 35
```

This answers the main diagnosis: the Step 23 CORRECT drop came from applying relaxed OFF_TOPIC arbitration without preserving all current correct-evidence paths first. The Step 24 guards prevented direct correct regressions, but did not produce a gate-passing full policy.

## Tradeoffs

Benefits:

- The new correct-preserving candidates proved that direct `CORRECT` regressions can be avoided.
- False `OFF_TOPIC` related-answer count can still be reduced strongly.
- `MISCONCEPTION` F1 remained high in all Step 24 candidates.

Costs:

- True `OFF_TOPIC` recall dropped in the main correct-preserving candidates in the fallback-only run.
- Accuracy and total errors failed the hard gates.
- Without semantic embeddings, correct paraphrase protection is much weaker.

## Remaining Weaknesses

- Local semantic model availability is currently broken in this environment.
- Correct paraphrase detection depends heavily on semantic similarity.
- OFF_TOPIC relaxation still pushes many rows into `INCORRECT`.
- `PARTIALLY_CORRECT` and `MISSING_KEY_CONCEPT` remain unstable middle labels.

## Recommendation For Step 25

Recommended next step:

```text
Step 25: repair or pin the local semantic dependency environment, then rerun Step 24.
```

Reason:

Step 24 produced a useful design direction, but the decisive experiment needs the same semantic-enabled conditions as the documented baseline. After semantic availability is restored, rerun:

```text
python training/answer_evaluation/analyze_offtopic_candidate_regressions.py
python training/answer_evaluation/compare_correct_preserving_offtopic_policies.py
python training/answer_evaluation/compare_evaluators.py
python training/answer_evaluation/audit_hybrid_decisions.py
python training/answer_evaluation/triage_selected_hybrid_errors.py
```

Do not integrate into the UI yet. Do not train a classifier yet.

## Step 25 Cleanup Note

Step 25 repaired the active Python environment and revalidated the semantic-enabled official baseline.
The Step 24 candidates remain experimental and are not the default. Step 24 fallback-only results must not
be used as promotion evidence; any future OFF_TOPIC promotion decision needs a fresh semantic-enabled run.
