"""Runs the jobs in kaggle/jobs.txt and keeps the answers in a private dataset, <you>/dihadi-recordings.

Tries the fast server first. If it does not start, the same jobs run through Transformers, more slowly.
The code and the job list are fetched again before each job, so a fix does not need a new notebook run.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = pathlib.Path(__file__).parents[1]
REC = ROOT / "recordings"
URL = "http://127.0.0.1:8000"
EVERY = 120  # seconds between saves
WAIT = 60  # minutes to wait for new jobs once the list is done
lock, done = threading.Lock(), threading.Event()
serving: dict = {}  # the server started here: its process and which model it holds


def save(note: str) -> bool:
    with lock:
        p = subprocess.run([sys.executable, str(ROOT / "kaggle/save.py"), *note.split()], capture_output=True, text=True)
    if p.returncode:
        print("save failed, will try again:", (p.stderr.strip().splitlines() or ["no message"])[-1], flush=True)
    return not p.returncode


def keep_saving():
    while not done.wait(EVERY):
        save("in progress")


def refresh():
    """The newest code and job list. Recordings and results are left alone."""
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    for c in (["git", "fetch", "-q", "origin", branch], ["git", "checkout", "-q", "FETCH_HEAD", "--", "kaggle", "eval", "dihadi", "data"]):
        if subprocess.run(c, cwd=ROOT).returncode:
            return


def jobs() -> list[str]:
    return [ln.strip() for ln in (ROOT / "kaggle/jobs.txt").read_text().splitlines() if ln.strip() and ln[0] != "#"]


def healthy() -> bool:
    try:
        urllib.request.urlopen(URL + "/health", timeout=10)
        return True
    except OSError:
        return False


def stop_server():
    """Only ever the server started here."""
    p = serving.pop("process", None)
    serving.clear()
    if p and p.poll() is None:
        os.killpg(p.pid, 15)
        try:
            p.wait(60)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, 9)
            p.wait(60)
    time.sleep(15)  # until the cards are empty


def start_server(which: str = "patram") -> bool:
    stop_server()
    log = REC / "log_server.txt"
    with open(log, "w") as f:
        p = subprocess.Popen(["bash", str(ROOT / "kaggle/serve.sh"), which], stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    serving.update(process=p, which=which)
    os.environ["DIHADI_SERVED"] = which
    print(f"Starting the model server for {which}. This takes 5 to 15 minutes the first time.", flush=True)
    for _ in range(180):  # half an hour
        if healthy():
            print("The server is up.", flush=True)
            return True
        if p.poll() is not None:
            break
        time.sleep(10)
    stop_server()
    print("The server did not start. Last lines of its log:\n" + "\n".join(log.read_text().splitlines()[-25:]), flush=True)
    return False


def server() -> bool:
    """Up to three tries. After a failure, give a fix to serve.sh fifteen minutes to arrive."""
    for _ in range(3):
        before = (ROOT / "kaggle/serve.sh").read_text()
        if start_server():
            return True
        save("server did not start")
        for _ in range(15):
            time.sleep(60)
            refresh()
            if (ROOT / "kaggle/serve.sh").read_text() != before:
                break
        else:
            return False
    return False


def run(job: str) -> int:
    print("\n==", job, flush=True)
    args = job.removeprefix("fast ").removeprefix("qwen25 ").removeprefix("qwen ").split()
    with open(REC / f"log_{pathlib.Path(args[0]).stem}.txt", "w") as log:
        p = subprocess.Popen([sys.executable, "-u", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
    return p.wait()


def main():
    save("fetch")
    if not save("started"):
        sys.exit("Answers cannot be saved, so this stops here rather than waste GPU time.")
    threading.Thread(target=keep_saving, daemon=True).start()
    fast = server()
    if fast:
        os.environ.update(DIHADI_VLLM_URL=URL, DIHADI_SETUP="vllm 0.30.0, float16, 2x T4")
    else:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "accelerate", "einops"], check=False)
    finished, idle = set(), 0
    while idle < WAIT:
        refresh()
        todo = [j for j in jobs() if j not in finished and (fast or not j.startswith(("fast", "qwen")))]
        if not todo:
            idle += 1
            time.sleep(60)
            continue
        if todo[0] == "stop":
            break
        idle = 0
        which = todo[0].split()[0] if todo[0].startswith("qwen") else "patram"
        if fast and (not healthy() or serving.get("which") != which):
            if not start_server(which):
                if which == "patram":
                    sys.exit("The server stopped and would not start again.")
                finished.add(todo[0])  # the other reader is a comparison, not the work itself
                save(f"{which} would not start: skipped {todo[0]}")
                continue
        code = run(todo[0])
        finished.add(todo[0])
        note = f"{'finished' if not code else f'stopped with code {code}'}: {todo[0]}"
        print(note, flush=True)
        save(note)
    done.set()
    save("all done")
    shutil.copytree(REC, "/kaggle/working/recordings", dirs_exist_ok=True, ignore=shutil.ignore_patterns(".cache"))  # a second copy, in the notebook's Output tab


if __name__ == "__main__":
    main()
