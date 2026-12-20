# Research protocol

The purpose of an experiment is to change a decision with evidence, not maximize experiment count. Follow the public research patterns of [Google Research](https://github.com/google-research/google-research) (separable projects), [OpenAI Evals](https://github.com/openai/evals/blob/main/docs/build-eval.md) (versioned evaluation definitions and datasets), and [MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/) (run metadata, parameters, metrics and artifacts). This repository borrows the principles, not their internal processes or tooling.

## Before a run
- Stable experiment ID, question, why it matters, expected decision, falsifiable hypothesis, baseline and comparison, controls, metrics/denominators, negative cases, stop/acceptance criteria.
- Freeze independent labels, data version/hash, code/upstream/model pins, environment and config. Record planned versus available capabilities; no fabricated substitutions.
- Check existing prior work, issues and tests; avoid duplicate contribution proposals. Use only fictional or approved public data. Separate local integration behavior from upstream contract.

## During and after a run
- Give each run its own ID and immutable input/output artifacts; retain failed attempts, exact commands, tool errors, timing and resource/usage measurement.
- Record intended vs executed arms and exact result; preserve original labels/results. Append corrections with rationale, revised version and independent review. Distinguish repeat requests from independent scenarios.
- Independently recalculate deterministic metrics, check dataset integrity and reported reproduction; document anything unavailable. Never mark an experiment reproduced without evidence.
- Separate the technical result, generalization limit, possible transfer and upstream GO/NO-GO. No upstream issue/PR without owner authorization. Public repo never contains employer inputs, confidential architecture, private identifiers, secrets or unreviewed runtime artifacts.

## Folder and record template

```text
research/<area>/
  00-home/index.md
  00-home/current-priorities.md
  knowledge/{decisions,patterns,debugging}/
  experiments/<id>-<topic>/
    PLAN.md
    RESULTS.md
    ARTIFACTS.md
    # executable fixtures/harness and run metadata as needed
  sessions/YYYY-MM-DD.md
  raw/README.md
  log.md
```

Only create additional knowledge files when they carry a durable lesson. A report should identify the original evidence, question, dataset, pins, plan vs execution, metrics, limitations, reproduction commands, artifact links/hashes, independent checks, conclusion, applicability and next action. A missing artifact is a blocker, not an empty placeholder file pretending to be evidence. Do not split a small run into unnecessary documents. Keep the master index navigational and root README short.

## Storage
Git holds public-safe source, plans, small frozen data, result tables and manifests. Larger public-safe raw files may be stored externally with versioned, content-hashed references. Unreviewed raw files stay outside Git until reviewed. Do not add an experiment tracking platform or duplicate data storage until scale warrants it. Read-only source review, separately verified runtime experiments and cognitive evaluation are different evidence levels.
