"""Writes kaggle/dihadi.ipynb. The notebook is thin on purpose: the work is in the repository."""
import json, pathlib
def md(s): return dict(cell_type="markdown", metadata={}, source=s)
def code(s): return dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s)
BR = "claude/quirky-clarke-5zoy4v"
cells = [
    md("# Dihadi: read with Patram 1.5\n\nBefore running:\n1. **Settings → Accelerator → GPU T4 x2**, and **Internet on**\n2. **Add-ons → Secrets**: add `HF_TOKEN`, from the Hugging Face account that accepted the Patram 1.5 terms. It needs *write* access, because the answers are saved to a private dataset in that account.\n\nThen **Save Version → Save & Run All**. It runs for a few hours with the tab closed. Answers are saved every two minutes, so if it stops, run it again and it carries on. The jobs are listed in `kaggle/jobs.txt`; when they are done it waits an hour for new ones, then ends."),
    code("import os\nfrom kaggle_secrets import UserSecretsClient\nos.environ['HF_TOKEN'] = UserSecretsClient().get_secret('HF_TOKEN')\nos.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'\n!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv"),
    code(f"%cd /kaggle/working\n!test -d Dihadi || git clone -q -b {BR} https://github.com/keshav-kr-agrawal/Dihadi\n%cd Dihadi\n!git pull -q\n!pip install -q -r kaggle/requirements.txt"),
    code("# Pick up earlier answers, then read, saving to a private dataset in your own Hugging Face account.\n!python kaggle/run.py"),
]
pathlib.Path(__file__).with_name("dihadi.ipynb").write_text(json.dumps(dict(cells=cells, metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python"), language_info=dict(name="python")), nbformat=4, nbformat_minor=5), indent=1))
