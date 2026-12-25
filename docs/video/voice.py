"""Speaks docs/video/script.json with ElevenLabs, sets each line's length from its audio, and writes voice.wav.

  python docs/video/voice.py OUT_FOLDER      needs ELEVENLABS_API_KEY and ffmpeg
"""
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

HERE, OUT = pathlib.Path(__file__).parent, pathlib.Path(sys.argv[1])
VOICE = os.environ.get("VOICE", "Xb7hH8MSUJpSbSDYk0k2")  # Alice, one of ElevenLabs' stock voices
LEAST = {"digit": 6.0}  # seconds the drawing needs, where that is longer than the words
GAP = 0.55

lines = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
OUT.mkdir(parents=True, exist_ok=True)
say, parts = [x.get("say", x["t"]) for x in lines], []
for i, text in enumerate(say):
    f = OUT / f"{i:02}.mp3"
    if not f.exists():
        body = dict(text=text, model_id="eleven_multilingual_v2", seed=28, voice_settings=dict(stability=0.55, similarity_boost=0.8, speed=1.0), previous_text=" ".join(say[max(0, i - 2):i]), next_text=" ".join(say[i + 1:i + 2]))
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128", json.dumps(body).encode(), {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", ""), "content-type": "application/json"})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    long = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout)
    lines[i]["d"] = round(max(long + GAP, LEAST.get(lines[i]["s"], 0)), 2)
    print(f"{long:5.2f} s -> {lines[i]['d']:5.2f}  {text}")
    parts.append(f"[{i}:a]aresample=44100,apad,atrim=0:{lines[i]['d']}[a{i}]")
graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(lines))) + f"concat=n={len(lines)}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11[a]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *[x for i in range(len(lines)) for x in ("-i", str(OUT / f"{i:02}.mp3"))], "-filter_complex", graph, "-map", "[a]", "-ar", "44100", str(OUT / "voice.wav")], check=True)
(HERE / "script.json").write_text("[\n" + ",\n".join(" " + json.dumps(x, ensure_ascii=False) for x in lines) + "\n]\n", encoding="utf-8")
print("total", round(sum(x["d"] for x in lines), 1), "s")
