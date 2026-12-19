# NetSentinel AI model card

- **Model:** positive-evidence classifier using Laplace-smoothed class priors and Bernoulli signal likelihoods.
- **Inputs:** normalized canonical alert types in one incident, from illustrative Fabric, ISP and SolarWinds schemas.
- **Outputs:** ranked hypotheses, relative scores over six known classes, provisional flag and fixed-topology candidate.
- **Training data:** 960 generated incidents; held-out evaluation data: 360 generated with a different seed. Synthetic data only.
- **Metrics:** 85% full-evidence classification accuracy versus 17.5% with one alert; exact confusion matrix in metrics.json.
- **Intended use:** education, demonstration and experimental read-only incident triage.
- **Out-of-scope:** live automated remediation, security-policy deployment, production outage guarantees, unseen fault classes, unverified multi-fault diagnosis.
- **Limitations:** no learned graph localization, no calibrated score, no model-weight updates during streaming inference, no vendor-certified input adapters, no real incident dataset, static dependency graph, simplified deduplication, synthetic label-generation bias.
- **Weights:** JSON parameters in models/weights.json; generated locally and independently reproducible. These are not a pretrained LLM or weights trained using Adaption.
- **Safety:** suggestions only; validate independently and use organizational change control before any action.
