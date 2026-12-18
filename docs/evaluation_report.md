# Evaluation report (generated)

Dataset: 30 synthetic cases. Run `python -m evaluation.run_evaluation` to regenerate.

No paid model calls are made; local estimated cost is $0.00 per lead. Latency is the measured local rule-engine time, not network latency. Requirement extraction coverage is a proxy, not field-by-field accuracy, because complete gold field annotations are not present.

## v1

- Accuracy: 90.0%
- Hot recall: 100.0%
- Mean latency: 0.241 ms
- Field extraction proxy: 70.0%
- Routing correctness: 100.0%
- SQLite cross-source duplicate handling: 100.0%

Confusion matrix: `{'HOT': {'HOT': 8, 'WARM': 0, 'COLD': 0}, 'WARM': {'HOT': 0, 'WARM': 5, 'COLD': 3}, 'COLD': {'HOT': 0, 'WARM': 0, 'COLD': 14}}`
Per class precision: `{'HOT': 1.0, 'WARM': 1.0, 'COLD': 0.8235294117647058}`
Per class recall: `{'HOT': 1.0, 'WARM': 0.625, 'COLD': 1.0}`

## v2

- Accuracy: 90.0%
- Hot recall: 100.0%
- Mean latency: 0.159 ms
- Field extraction proxy: 70.0%
- Routing correctness: 100.0%
- SQLite cross-source duplicate handling: 100.0%

Confusion matrix: `{'HOT': {'HOT': 8, 'WARM': 0, 'COLD': 0}, 'WARM': {'HOT': 0, 'WARM': 5, 'COLD': 3}, 'COLD': {'HOT': 0, 'WARM': 0, 'COLD': 14}}`
Per class precision: `{'HOT': 1.0, 'WARM': 1.0, 'COLD': 0.8235294117647058}`
Per class recall: `{'HOT': 1.0, 'WARM': 0.625, 'COLD': 1.0}`

## Failure analysis

Ambiguous examples are labeled COLD for this harness; they do not establish how ambiguous production leads should be labeled. The local parser misses names, locations, phone variants, and nuanced budgets. Sensitive cases are routed for human review. Duplicate handling was measured by replaying duplicate cases through SQLite with distinct idempotency keys and shared email identity across website and Instagram. Version 2 only changes clarifying questions, so identical classification metrics are expected. This small constructed set is not representative of deployment traffic.