"""Uploads a copy of recordings/ to the private dataset <you>/dihadi-recordings. `save.py fetch` brings it back instead.

It runs in its own process, so installing packages while a job is running cannot break it.
"""
import pathlib
import shutil
import sys
import tempfile
import time

from huggingface_hub import HfApi, snapshot_download

REC = pathlib.Path(__file__).parents[1] / "recordings"
note = " ".join(sys.argv[1:]) or "in progress"
api = HfApi()
repo = api.whoami()["name"] + "/dihadi-recordings"
if note == "fetch":
    api.create_repo(repo, repo_type="dataset", private=True, exist_ok=True)
    REC.mkdir(exist_ok=True)
    snapshot_download(repo, repo_type="dataset", local_dir=REC)
else:
    with tempfile.TemporaryDirectory() as d:  # a copy, because a job may be adding lines while this uploads
        c = pathlib.Path(d) / "r"
        shutil.copytree(REC, c, ignore=shutil.ignore_patterns(".cache"))
        (c / "status.txt").write_text(f"{time.strftime('%F %T', time.gmtime())} UTC {note}\n")
        api.upload_folder(folder_path=c, repo_id=repo, repo_type="dataset", commit_message=note)
