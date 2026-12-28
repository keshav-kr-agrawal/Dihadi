"""Makes the film's sound from script.json: the voices, the small sounds and the music, and writes voice.wav.

  python docs/video/voice.py OUT_FOLDER [inside.json]      needs ELEVENLABS_API_KEY, ffmpeg and numpy

Each take is transcribed again. That checks what was really said, and gives the time of every word, which the
picture is cut to. The times go back into script.json: "at" is a line's start, "w" the start of each caption word.
"""
import difflib
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE, OUT, SR = pathlib.Path(__file__).parent, pathlib.Path(sys.argv[1]), 44100
API, KEY = "https://api.elevenlabs.io/v1/", os.environ.get("ELEVENLABS_API_KEY", "")
# Voices from ElevenLabs' public library. All of them are synthetic.
VOICES = dict(n="bajNon13EdhNMndG3z05", worker="P5Y7cJhVoUoFVrXgyLyN", app="OtEfb2LVzIE45wdYe54M", bn="KYiVPerWcenyBTIvWbfY", pa="wlmwDR77ptH6bKHZui0l")
VOICES.update({"or": "3gsg3cxXyFLcGIfNbM6C", "as": "P7vsEyTOpZ6YUTulin8m"})


def post(path, body, kind="application/json"):
    return urllib.request.urlopen(urllib.request.Request(API + path, body, {"xi-api-key": KEY, "content-type": kind}), timeout=150).read()


def made(name, path, **body):
    f = OUT / name
    if not f.exists():
        f.write_bytes(post(path, json.dumps(body).encode()))
    return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()


def tight(x, keep=0.20, over=0.30):
    """Cut the silence at both ends, and shorten pauses over .30 s to .20 s."""
    h = SR // 100
    e = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)])
    loud = e > max(0.004, e.max() * 0.018)
    i, b = max(0, np.flatnonzero(loud)[0] - 2), min(len(e), np.flatnonzero(loud)[-1] + 9)
    s, cuts = i, []
    while i < b:
        j = i + 1
        while not loud[i] and j < b and not loud[j]:
            j += 1
        if (j - i) / 100 > over and j < b:
            cuts.append((s, i + int(keep * 50)))
            s = j - int(keep * 50)
        i = j
    fade, y = int(0.006 * SR), np.zeros(int(0.006 * SR), np.float32)
    for p, q in [*cuts, (s, b)]:
        c = x[p * h:q * h].copy()
        c[:fade] *= np.linspace(0, 1, fade)
        c[-fade:] *= np.linspace(1, 0, fade)
        y = np.concatenate([y[:-fade], y[-fade:] + c[:fade], c[fade:]])
    return y


def save(f, x):
    with wave.open(str(f), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", ""))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def heard(f):
    """The words in a take and when each starts."""
    cache = f.with_suffix(".json")
    if not cache.exists():
        b = "part"
        cache.write_bytes(post("speech-to-text", f'--{b}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + f.read_bytes() + f"\r\n--{b}--\r\n".encode(), "multipart/form-data; boundary=" + b))
    return [(w["text"], w["start"]) for w in json.loads(cache.read_text())["words"] if w["type"] == "word"]


def times(text, words, long):
    """A start time for every word of the caption, from the words that were heard."""
    norm = lambda s: re.sub(r"\W", "", s.lower())
    a, b = [norm(x) for x in text.split()], [norm(x) for x, _ in words]
    known = {m.a + k: words[m.b + k][1] for m in difflib.SequenceMatcher(None, a, b, False).get_matching_blocks() for k in range(m.size)}
    known = {0: 0.0, **known, len(a): long}
    return [round(float(np.interp(i, sorted(known), [known[k] for k in sorted(known)])), 2) for i in range(len(a))]


def take(i):
    x = lines[i]
    y = tight(made(f"{i:02}_{x['v']}.mp3", f"text-to-speech/{VOICES[x['v']]}?output_format=mp3_44100_128", text=x["say"], model_id="eleven_v4", voice_settings=dict(speed=1.1 if x["v"] == "n" else 1.0, stability=0.4)))
    f = OUT / f"{i:02}_{x['v']}.wav"
    save(f, y)
    return y * 0.11 / np.sqrt((y[abs(y) > 0.01] ** 2).mean()), heard(f)


SOUNDS = dict(note="A single crisp banknote being laid down on a wooden table, close, dry, one hit", paper="One sheet of paper sliding quickly and landing on a desk, close, dry",
              pages="Hundreds of sheets of paper fluttering and rushing past the ear, fast whoosh, dry", pen="One quick stroke of a marker pen drawing a box on paper, close, dry",
              stamp="One firm rubber stamp hitting paper on a desk, close, dry", tick="One tiny wooden click, close, dry, very short", tear="A small scrap of paper being peeled off a page, close, dry",
              ping="Soft short phone message pop, warm, not electronic")
MUSIC = ("Instrumental only. Minimal modern Indian documentary underscore, 104 bpm: dry hand-played dholak and tabla pulse, plucked sitar-like string ostinato in short notes, warm upright bass, light finger snaps. "
         "Curious and determined, forward moving, sparse, leaves space for a narrator. Starts immediately with plucks, drops to near silence around 24 seconds, builds again, ends with one clean resolved hit. No vocals, no synth pads.")

SCRIPT = HERE / (sys.argv[2] if len(sys.argv) > 2 else "script.json")  # inside.json is the part about the pipeline and the real runs
film = json.loads(SCRIPT.read_text(encoding="utf-8"))
lines = film["lines"]
OUT.mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(5) as pool:
    takes = list(pool.map(take, range(len(lines))))
    sounds = dict(zip(SOUNDS, pool.map(lambda k: made(f"fx_{k}.mp3", "sound-generation", text=SOUNDS[k], duration_seconds=1.8 if k == "pages" else 0.9, prompt_influence=0.6), SOUNDS)))
music = made("music.mp3", "music?output_format=mp3_44100_128", prompt=MUSIC, music_length_ms=92000)

now = film["start"]
for x, (y, words) in zip(lines, takes):
    long = len(y) / SR
    x["at"], x["d"] = round(now, 2), round(long, 2)
    x["w"] = times(x["t"], words, long)
    now += x.get("next", long + x.get("gap", 0.2))
    print(f"{x['at']:6.2f} {long:5.2f}  {' '.join(w for w, _ in words)}")
film["total"] = round(now, 2)
n = int(film["total"] * SR)
voice, extra = np.zeros(n + SR * 5), np.zeros(n + SR * 5)
for x, (y, _) in zip(lines, takes):
    a = int(x["at"] * SR)
    voice[a:a + len(y)] += y
    for name, at, *loud in x.get("fx", []):
        s = sounds[name]
        s = s[max(0, np.flatnonzero(abs(s) > abs(s).max() * 0.15)[0] - 200):]
        a = max(0, int((x["at"] + at) * SR))
        extra[a:a + len(s)] += s / abs(s).max() * (loud[0] if loud else 0.25)
# script.json's "music" says which stretch plays when: [film second, music second, loudness]. It was laid by ear to this take.
m, join = np.zeros(n + SR), SR // 5
for (a, b, loud), (z, *_) in zip(film["music"], [*film["music"][1:], [film["total"] + 1]]):
    a, b, z = int(a * SR), int(b * SR), int(z * SR)
    part = music[b:b + z - a + join] * loud
    part[:join] *= np.linspace(0, 1, join) if a else 1
    part[-join:] *= np.linspace(1, 0, join)
    part = part[:len(m) - a]
    m[a:a + len(part)] += part
# It steps back while someone speaks.
k = SR // 5
speaking = np.convolve(np.convolve(abs(voice) > 0.01, np.ones(k) / k, "same") > 0.05, np.ones(k) / k, "same")[:n]
m = m[:n] / np.sqrt((music ** 2).mean()) * 0.07 * (1 - 0.6 * speaking)
save(OUT / "mix.wav", (voice[:n] + extra[:n] + m) * 0.8)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT / "mix.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), OUT / "voice.wav"], check=True)
film["lines"] = lines
SCRIPT.write_text(f'{{"start": {film["start"]}, "total": {film["total"]}, "music": {json.dumps(film["music"])}, "lines": [\n' + ",\n".join(" " + json.dumps(x, ensure_ascii=False) for x in lines) + "\n]}\n", encoding="utf-8")
print("total", film["total"], "s")
