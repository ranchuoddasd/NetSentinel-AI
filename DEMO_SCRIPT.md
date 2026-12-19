# 3-minute demonstration and release checklist

**0:00 – 0:30** Problem: correlated symptoms arrive across network domains; first-alert diagnosis may be wrong. Show the architecture from README.

**0:30 – 1:30** Run python netsentinel.py serve. Open http://127.0.0.1:8765 and select Congestion vs optical fault. Ingest each alert and show the provisional diagnosis, its change, the final candidate root and potential dependent services.

**1:30 – 2:00** Replay WAN circuit outage. Show duplicate suppression and the potential blast radius. Stress that graph reachability is not observed application outage.

**2:00 – 2:30** Show metrics.json and the held-out synthetic comparison: 17.5% first-alert vs 85.0% full-evidence, 360 tests. Explain that both data partitions share generator rules.

**2:30 – 3:00** Show the model weights and tests. Close with next steps: authorized real incident data, calibrated scores, changing topology and approval workflows.

Release checklist:
- [ ] Run the demo locally and record it if desired.
- [ ] Review article for personal voice and attribution.
- [ ] Create a new GitHub repository and upload the extracted source files, datasets and model parameters.
- [ ] Decide on a software license before making the repository public.
- [ ] Add your actual repository link to the published article.
- [ ] If pursuing the HackCulture challenge, verify whether a late submission is accepted; use the required Adaption workflow and publish the required model artifacts. Do not claim challenge compliance based on this local demo alone.
