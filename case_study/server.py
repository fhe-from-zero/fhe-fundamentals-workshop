"""The AI service, run as its own process: python case_study/server.py <exchange_folder>

It can read only the files the client put in the exchange folder (context, public evaluation keys,
encrypted features). It writes back an encrypted result and a short log. No secret key is involved.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fhe_core  # noqa: E402

wire = Path(sys.argv[1])
t0 = time.perf_counter()
server = fhe_core.Server(wire, fhe_core.load_model())
load_s = time.perf_counter() - t0
compute_s = server.predict()
log = {
    "files_received": sorted(f for f in os.listdir(wire) if f != "result.ct" and not f.endswith(".json")),
    "secret_key_present": any("secret" in f for f in os.listdir(wire)),
    "load_seconds": round(load_s, 3),
    "compute_seconds": round(compute_s, 3),
    "result_bytes": os.path.getsize(wire / "result.ct"),
}
(wire / "server_log.json").write_text(json.dumps(log, indent=2))
print(json.dumps(log))
