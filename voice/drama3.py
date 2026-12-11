"""Drama 3 through audio.cpp's HTTP server: preflight, start, synthesize, stop.

UNTESTED ON THE GPU (staged while the card was busy). Tested without weights: the binary starts,
parses the generated config and answers /health and /v1/models (see RUN.md, "what was tested").

  python drama3.py preflight        # checks only, loads nothing
  python drama3.py serve            # start the server in the foreground (Ctrl-C stops it)
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from voicelib import CONFIG, VOICE, audiocpp_bin, audiocpp_env, gpu_free_mib, ram_available_mib

C = CONFIG["drama3"]
# DRAMA3_GGUF: an absolute path to a copy of the weights on a faster disk (RUN.md, step 1.4)
GGUF = Path(os.environ.get("DRAMA3_GGUF") or VOICE / C["gguf"])
BASE = f"http://{C['host']}:{C['port']}"


def ram_needed_mib(profile: dict) -> int:
    """Server RSS (about 4.3 GB measured) plus page cache for the CPU expert layers (about 0.45 GB each)."""
    return 4000 + 450 * int(profile.get("moe_cpu_expert_layers", 0))


def fitting_profile(free_mib: int | None, ram_mib: int) -> dict | None:
    """The first profile that fits both the free VRAM and the available RAM, or None."""
    for p in C["profiles"]:
        if free_mib is not None and free_mib >= p["min_free_vram_mib"] and ram_mib >= ram_needed_mib(p):
            return p
    return None


def pick_profile(free_mib: int | None, force: str | None = None) -> dict:
    if force:
        for p in C["profiles"]:
            if p["name"] == force:
                return p
        raise SystemExit(f"no profile named {force}")
    if free_mib is None:
        raise SystemExit("nvidia-smi gave no answer; pass --profile explicitly")
    for p in C["profiles"]:
        if free_mib >= p["min_free_vram_mib"]:
            return p
    raise SystemExit(f"only {free_mib} MiB of VRAM free: too little for Drama 3. Stop the training job first "
                     f"(sbg stop phystrain, with its owner's agreement). See RUN.md step 1.")


def preflight(force_profile: str | None = None, backend: str = "cuda") -> dict:
    gguf = GGUF
    problems = []
    if not gguf.exists():
        problems.append(f"missing weights: {gguf} (run scripts/download.sh)")
    try:
        audiocpp_bin("audiocpp_server")
    except FileNotFoundError as e:
        problems.append(str(e))
    ram = ram_available_mib()
    free = gpu_free_mib()
    if healthy() and backend == "cuda":
        # a server started earlier (python drama3.py serve) already holds the card: use it as it is
        saved = VOICE / "cache" / "drama3-profile.json"
        prof = json.loads(saved.read_text()) if saved.exists() else {"name": "running", "moe_cpu_expert_layers": "?"}
        print(f"preflight ok: server already up on {BASE}, profile {prof['name']}")
        return prof
    if problems:
        raise SystemExit("preflight failed:\n  - " + "\n  - ".join(problems))
    prof = pick_profile(free, force_profile) if backend == "cuda" else {"name": "cpu", "moe_cpu_expert_layers": 40,
                                                                         "moe_cpu_expert_mmap": True}
    if ram < ram_needed_mib(prof):
        raise SystemExit(f"preflight failed: only {ram} MiB RAM available, profile {prof['name']} wants "
                         f"{ram_needed_mib(prof)} (CPU expert banks are read through the page cache; with less they thrash)")
    print(f"preflight ok: VRAM free {free} MiB, RAM available {ram} MiB, profile {prof['name']} "
          f"({prof['moe_cpu_expert_layers']} of 40 expert layers on CPU)")
    return prof


def write_server_config(profile: dict, backend: str = "cuda", lazy: bool = True) -> Path:
    sess = {k: v for k, v in profile.items() if k not in ("name", "min_free_vram_mib")}
    sess["fish_drama3.context_length"] = C["context_length"]
    for k, v in C.get("session_options", {}).items():
        sess[k] = str(VOICE / v) if k.endswith("_dir") else v
    (VOICE / "cache" / "audiocpp").mkdir(parents=True, exist_ok=True)
    cfg = {
        "host": C["host"], "port": C["port"], "backend": backend, "threads": C["threads"],
        "lazy_load": lazy, "max_loaded_models": 1, "idle_unload_ms": 3600000, "ui": False,
        "models": [{
            "id": C["model_id"], "family": "fish_drama3", "path": str(GGUF),
            "task": "tts", "mode": "offline", "session_options": sess,
            "default_request_options": dict(C["request_options"]),
        }],
    }
    (VOICE / "cache" / "drama3-profile.json").write_text(json.dumps(profile))
    out = VOICE / "cache" / "drama3-server.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, indent=1))
    return out


def _get(path: str, timeout=5):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return r.status, r.read()


def healthy() -> bool:
    try:
        return _get("/health")[0] == 200
    except Exception:
        return False


class Server:
    """Context manager: starts audiocpp_server as a child (it dies with this process), or reuses a running one."""

    def __init__(self, profile: dict, backend: str = "cuda"):
        self.profile, self.backend, self.proc = profile, backend, None

    def __enter__(self):
        if healthy():
            print(f"reusing the server already listening on {BASE}")
            return self
        cfg = write_server_config(self.profile, self.backend)
        (VOICE / "logs").mkdir(exist_ok=True)
        log = VOICE / "logs" / "drama3-server.log"
        self.proc = subprocess.Popen(
            [str(audiocpp_bin("audiocpp_server")), "--config", str(cfg), "--log", "--log-file", str(log)],
            env=audiocpp_env(), stdout=open(VOICE / "logs" / "drama3-server.out", "ab"), stderr=subprocess.STDOUT)
        t0 = time.time()
        while not healthy():
            if self.proc.poll() is not None:
                raise SystemExit(f"audiocpp_server exited with {self.proc.returncode}; see {log} and drama3-server.out")
            if time.time() - t0 > 120:
                self.proc.kill()
                raise SystemExit("audiocpp_server did not answer /health within 120 s")
            time.sleep(0.5)
        print(f"server up on {BASE} (weights load on the first request), log {log}")
        return self

    def __exit__(self, *exc):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(30)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def synth(text: str, ref_wav: str | None, ref_text: str | None, seed: int, max_tokens: int,
          previous_takes: list | None = None, timeout: int = 900) -> bytes:
    """One take. `text` may start with a [free-form direction] and carry inline tags. Returns WAV bytes."""
    # field names per audio.cpp app/server/README.md (v0.9.8): seed and max_tokens are top-level speech fields,
    # model request options go in "options", the reference is voice_ref + reference_text (paths on this machine)
    body = {"model": C["model_id"], "input": text, "response_format": "wav",
            "seed": int(seed), "max_tokens": int(max_tokens)}
    if previous_takes:
        body["options"] = {"previous_takes": json.dumps(previous_takes)}
    if ref_wav:
        body["voice_ref"] = str(ref_wav)
        body["reference_text"] = ref_text or ""
    req = urllib.request.Request(BASE + "/v1/audio/speech", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:500].decode(errors='replace')}") from None
    if data[:4] != b"RIFF":
        raise RuntimeError(f"not a WAV: {data[:200]!r}")
    return data


def max_tokens_for(text_chars: int) -> int:
    """Frame cap for a short line: generous (slow speech at 8 chars/s plus 4 s), so a looping take is cut early."""
    return int(C["frames_per_second"] * (text_chars / 8.0 + 4.0))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["preflight", "serve", "config", "fits"])
    ap.add_argument("--profile")
    ap.add_argument("--backend", default="cuda", choices=["cuda", "cpu"])
    a = ap.parse_args()
    if a.cmd == "fits":  # exit 0 when a profile fits the free VRAM and RAM now (for wait loops)
        p = fitting_profile(gpu_free_mib(), ram_available_mib())
        print(p["name"] if p else "none")
        sys.exit(0 if p else 1)
    if a.cmd == "config":  # write the server config without touching the GPU checks
        p = pick_profile(None, a.profile or "gpu16")
        print(write_server_config(p, a.backend))
        sys.exit(0)
    prof = preflight(a.profile, a.backend)
    if a.cmd == "serve":
        # SIGTERM must unwind through Server.__exit__, or the server child keeps the card
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
        with Server(prof, a.backend) as s:
            try:
                (s.proc.wait() if s.proc else time.sleep(10 ** 9))
            except KeyboardInterrupt:
                pass
