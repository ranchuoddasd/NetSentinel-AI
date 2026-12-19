"""Upload NetSentinel's instruction CSV and launch a small AutoScientist run.
Requires the Adaption SDK. Account and credits must be activated first.
No credentials are stored, and training is never launched without confirmation.
"""
import os, time, getpass
from pathlib import Path
from adaption import Adaption

if not os.environ.get("ADAPTION_API_KEY"):
    os.environ["ADAPTION_API_KEY"] = getpass.getpass("Adaption API key (hidden; not saved): ")
client = Adaption()
csv_path = Path(__file__).with_name("NetSentinel_Adaption_Train.csv")
if not csv_path.exists():
    raise SystemExit("Place the training CSV next to this script.")
dataset = client.datasets.upload_file(
    str(csv_path), processing_mode="raw",
    column_mapping={"prompt":"prompt", "completion":"completion"}
)
print("Dataset ID:", dataset.dataset_id, flush=True)
deadline = time.monotonic()+900
while time.monotonic() < deadline:
    status = client.datasets.get_status(dataset.dataset_id)
    if status.status == "failed":
        raise RuntimeError(f"Upload processing failed: {status.error_data}")
    if status.row_count is not None:
        break
    time.sleep(5)
else:
    raise TimeoutError("Ingestion is still pending. Check the dataset ID in the Adaption app.")
print("Imported rows:", status.row_count)
if status.row_count < 1000:
    raise SystemExit("Dataset has fewer than 1,000 processed rows; check before launching.")
print("Planned model: Qwen/Qwen3.5-0.8B, supervised instruction tuning, no extra augmentation.")
print("Confirm available credits and estimated run cost in Adaption first. Training can take hours.")
if input("Type LAUNCH only after reviewing cost/credits: ").strip() != "LAUNCH":
    raise SystemExit("Dataset is uploaded. Training was not launched.")
run = client.autoscientist.create(
    dataset_id=dataset.dataset_id,
    model="Qwen/Qwen3.5-0.8B",
    training_method="instruction",
    augmentation_domain_rows=0,
    augmentation_general_rows=0,
)
print("Run ID:",run.id,"status:",run.status,flush=True)
print("Monitor this run in the app. Download the best checkpoint after success.")
