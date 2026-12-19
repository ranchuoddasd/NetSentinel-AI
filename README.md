# NetSentinel AI
**Adaptive Network Incident Intelligence** | An offline, reproducible proof of concept.

A network incident triage system that learns signal likelihoods from labeled synthetic incidents, updates ranked fault hypotheses as alerts arrive, correlates evidence with a dependency graph, and recommends read-only troubleshooting checks.

## Run in two minutes

Requires Python 3.10+ (standard library only). No API key, GPU, paid services or package installation.

```bash
python -m zipfile -e datasets.zip .
python netsentinel.py demo
python netsentinel.py serve
```

Open http://127.0.0.1:8765 in your browser. Select **Congestion vs optical fault**, click **Ingest next alert** repeatedly, and observe the hypothesis change. Try the WAN outage and policy regression demos too.

Rebuild the supplied model and data; reproduce test metrics:

```bash
python netsentinel.py build
python netsentinel.py evaluate
python -m unittest discover -s tests -v
```

## Architecture

```
Synthetic Fabric alerts | ISP alerts | SolarWinds alerts
                       |
            Illustrative source adapters
                       |
          Normalize + deduplicate per incident
                       |
      Learned signal likelihoods + ranked hypotheses
                       |
       Device evidence + dependency graph traversal
                       |
        Potential impact + recommended investigation
                       |
             Human decision / approval boundary
```

## Technical implementation

- The generator creates six balanced fault classes: WAN outage, BGP instability, optical failure, congestion, policy block and DNS failure.
- Train on 960 synthetic incidents (160 per class, seed 20261219).
- Evaluate on 360 separate synthetic incidents (60 per class, seed 20261220).
- Estimate class priors and per-class presence likelihoods using Laplace smoothing.
- During inference, unknown/not-yet-observed signals are not treated as negative evidence. Rank faults from the class prior multiplied by the likelihood of each distinct known signal. Normalize the scores across the six classes.
- Localize the root candidate only when at least one supporting alert is present at the fault's configured candidate node. This is a fixed-topology example, not general root-localization learning.
- Traverse the graph from the candidate to downstream devices and services. This estimates potential dependents, not observed outage or redundant-path availability.
- Mark low-margin, low-score or weakly supported cases provisional; recommend collecting more evidence. Duplicate canonical signal/device pairs are suppressed within an incident, not across separate incidents.
- Human approval is a policy boundary: no control-plane writes or automated remediation exist.

## Measured prototype results

| Metric | Result |
|---|---:|
| Majority baseline (balanced classes) | 16.7% |
| First-alert fault classification | 17.5% |
| Full-evidence fault classification | 85.0% |
| Correct configured root candidate (all test incidents) | 85.0% |
| Provisional flag (all test incidents) | 33.6% |

The improvement is 67.5 percentage points from first-alert to full-evidence classification, evaluated on the same held-out synthetic records. These are not real-world accuracy or savings claims. Data generation shares the same rules for both partitions, so the benchmark tests reproducibility under synthetic variation, not generalization to new networks. Scores are uncalibrated and correlated signals can inflate them.

## Demonstration: evolving evidence

| Evidence replay | Top hypothesis | Score | State |
|---|---|---:|---|
| Packet loss | Congestion | 36.1% | Provisional |
| CRC errors also observed | Optical failure | 59.4% | Provisional |
| High interface utilization | Congestion | 84.9% | Investigate |
| Queue drops | Congestion | 98.8% | Investigate |

The last result recommends inspecting leaf-01 and potential dependent services. A real operator must validate the root cause and impact before acting.

## Repository layout

- netsentinel.py — generator, training, inference, graph traversal, CLI.
- server.py / web/index.html — local browser dashboard and HTTP API.
- models/weights.json — portable probability parameters, vocabulary, priors.
- data/train.json, data/test.json — synthetic labeled datasets.
- data/demo.json, data/topology.json — interactive demo cases and graph.
- metrics.json — evaluation and confusion matrix.
- tests/test_netsentinel.py — regression tests.
- MODEL_CARD.md — model usage and limitations.
- ARTICLE.md — technical article draft.
- DEMO_SCRIPT.md — short walkthrough and release checklist.

## Deployment and next steps

This is a local demo, not a hardened service. For real environments: implement authenticated collectors, correlation windows, asset inventory and live topology ingestion, multi-fault detection, validation against incident labels, calibration, observability, approval orchestration, and secured deployment. Do not ingest employer data without authorization.

To experiment with Adaption or another model-training platform, map each record in data/train.json to input (events) and label (fault). Test using data/test.json only after training. The supplied weights belong to the local classifier; they are not Adaption-trained foundation-model weights. A challenge-compliant release would separately need organizer-approved training, model export and required publication links; no submission has been performed.


## Adaption Adaptive Intelligence Challenge status (19 December 2026)

The instruction dataset contains 1,604 synthetic training examples across seven output categories (including unknown/provisional) and 360 separately held-out synthetic evaluation examples. Both datasets are bundled with the original baseline datasets in datasets.zip; extract using `python -m zipfile -e datasets.zip .`. The 85% accuracy above is the local six-class baseline, not an Adaption model evaluation.

The user imported the 1,604-row dataset into Adaption and received an initial data quality score of 8/10. Adaption Visualize confirmed the distribution: unknown 299, BGP 235, DNS 233, congestion 218, optical 209, WAN 209, policy block 201. Adaptive Data was launched with prompt deduplication, hallucination mitigation and an evidence-grounded JSON Blueprint; the most recent observed status was running. AutoScientist training, comparative evaluation and model weight export remain pending at this checkpoint.

The optional NetSentinel_Adaption_Launch.py script shows a raw-data API alternative; do not launch a duplicate job if already running the UI workflow. The API script has passed syntax checks only and requires a live account, credits, and the Adaption SDK. Never commit API keys or credentials.
