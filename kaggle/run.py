"""Runs the reading jobs in order and keeps the answers in a private dataset, <you>/dihadi-recordings.

Tries the fast server first. If it does not start, the same jobs run through Transformers, more slowly.
"""
import os
import pathlib
import subprocess
import sys
import threading
import time
import urllib.request

from huggingface_hub import HfApi, snapshot_download

ROOT = pathlib.Path(__file__).parents[1]
REC = ROOT / "recordings"
JOBS = [["eval/orders.py", "--live"], ["eval/altered_pages.py", "--live"], ["eval/tablevqa.py", "--n", "100", "--live"]]
MORE = [["eval/tablevqa.py", "--start", "100", "--n", "1400", "--live", "--read-only"]]  # only worth it on the fast server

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


def start_server() -> bool:
    log = open(REC / "log_server.txt", "w")
    p = subprocess.Popen(["bash", str(ROOT / "kaggle/serve.sh")], stdout=log, stderr=subprocess.STDOUT)
    print("Starting the model server. This takes 10 to 15 minutes the first time.", flush=True)
    for _ in range(180):  # half an hour
        if p.poll() is not None:
            break
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5)
            print("The server is up.", flush=True)
            return True
        except OSError:
            time.sleep(10)
    p.kill()
    print("The server did not start, so this will use the slower route. Last lines of its log:")
    print("".join(open(REC / "log_server.txt").readlines()[-25:]), flush=True)
    return False


if start_server():
    os.environ["DIHADI_VLLM_URL"] = "http://127.0.0.1:8000"
    JOBS += MORE
    os.environ["DIHADI_SETUP"] = "vllm 0.30.0, float16, 2x T4"
else:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "accelerate", "einops"], check=False)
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
