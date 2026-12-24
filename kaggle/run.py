"""Runs the reading jobs in order and keeps the answers in a private dataset, <you>/dihadi-recordings."""
import pathlib
import subprocess
import sys
import threading
import time

from huggingface_hub import HfApi, snapshot_download

ROOT = pathlib.Path(__file__).parents[1]
REC = ROOT / "recordings"
JOBS = [["eval/orders.py", "--live"], ["eval/tablevqa.py", "--n", "100", "--live"]]

api = HfApi()
repo = api.whoami()["name"] + "/dihadi-recordings"
api.create_repo(repo, repo_type="dataset", private=True, exist_ok=True)
REC.mkdir(exist_ok=True)
snapshot_download(repo, repo_type="dataset", local_dir=REC)
done = threading.Event()


def save(note: str):
    (REC / "status.txt").write_text(f"{time.strftime('%F %T')} UTC {note}\n")
    api.upload_folder(folder_path=REC, repo_id=repo, repo_type="dataset", ignore_patterns=[".cache/*"], commit_message=note)


def keep_saving():
    while not done.wait(300):
        try:
            save("in progress")
        except Exception as e:  # noqa: BLE001 - a failed save must not stop the reading
            print("save failed, will try again:", e)


threading.Thread(target=keep_saving, daemon=True).start()
for job in JOBS:
    name = pathlib.Path(job[0]).stem
    print("\n==", *job, flush=True)
    with open(REC / f"log_{name}.txt", "w") as log:
        p = subprocess.Popen([sys.executable, "-u", *job], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            print(line, end="", flush=True)
            log.write(line)
    print("finished" if p.wait() == 0 else f"stopped with code {p.returncode}")
done.set()
save("finished")
