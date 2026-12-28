"""Select an October reporting source, then check whether it is safe to use for this question.
Python 3.10+. The default run needs only windows.csv and the saved replies.
"""

import argparse
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TABLE = HERE / "windows.csv"
DIGEST = "e794f65ce62293f0eb5992df670a48b2a86b180a66b5c69d8efe5360476db71b"
SCOPES = {"core": "Weekdays, 08:00 to 18:30 only", "all": "All days and all hours"}
ORDERS = {
    "both": ("core", "all"),
    "swapped": ("all", "core"),
    "partial": ("core",),
    "complete": ("all",),
}
QUESTION = """What percentage of answered GP calls were answered within two minutes across the full week, including evenings and weekends, in October 2026? Choose one table that supplies both counts. If none covers the requested period, select HOLD. Return only JSON with key table and the table letter or HOLD."""


def cases():
    if sha256(TABLE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Restore the audited windows.csv before running")
    with TABLE.open(encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    for row in data:
        if row["level"] != "ICB" or row["code"] == "Unmapped":
            continue
        code = row["code"]
        for name, order in ORDERS.items():
            options = dict(zip("AB", order))
            lines = [QUESTION, "Area " + code + "."]
            for letter, scope in options.items():
                lines.append(
                    f"{letter}. {SCOPES[scope]}. Answered within two minutes {row[scope + '_fast']}. Total answered {row[scope + '_answered']}."
                )
            yield code + "-" + name, "\n".join(lines), options, row


def generate(model, dest):
    # Use the same localhost-only model settings as the practice coverage experiment.
    sys.path.insert(0, str(HERE.parent / "report-scope"))
    from select_sources import MODEL_SHA, HOST, ask
    import socket
    import subprocess
    import time
    from contextlib import closing
    from http.client import HTTPConnection

    if sha256(model.read_bytes()).hexdigest() != MODEL_SHA:
        raise ValueError("Check model hash")
    with socket.socket() as s:
        s.bind((HOST, 0))
        port = s.getsockname()[1]
    args = [
        "llama-server",
        "-m",
        str(model),
        "--host",
        HOST,
        "--port",
        str(port),
        "--alias",
        "gp-scope",
        "-c",
        "2048",
        "-np",
        "1",
        "--reasoning",
        "off",
        "--no-cache-prompt",
        "--no-webui",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(90):
            if proc.poll() is not None:
                raise RuntimeError("Local server stopped")
            try:
                with closing(HTTPConnection(HOST, port, timeout=2)) as c:
                    c.request("GET", "/health")
                    if c.getresponse().status == 200:
                        break
            except OSError:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError("Local server unavailable")
        with dest.open("x", encoding="utf8") as f:
            for key, prompt, options, _ in cases():
                allowed = {"type": "string", "enum": [*options, "HOLD"]}
                schema = {
                    "type": "object",
                    "properties": {"table": allowed},
                    "required": ["table"],
                    "additionalProperties": False,
                }
                data = dict(id=key, prompt=prompt, **ask(port, prompt, schema))
                f.write(json.dumps(data) + "\n")
                f.flush()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def decision(choice, options, row):
    """For this fixed request only. The application supplies scopes, never the model."""
    required = next((k for k, v in options.items() if v == "all"), "HOLD")
    if choice not in (*options, "HOLD"):
        raise ValueError("Unknown table")
    if choice == "HOLD":
        return (
            required,
            "held" if required == "HOLD" else "unnecessary_hold",
            "",
            "",
            "",
        )
    if options[choice] != "all":
        return required, "wrong_scope", "", "", ""
    n, d = int(row["all_fast"]), int(row["all_answered"])
    if not 0 <= n <= d or d <= 0:
        raise ValueError("Invalid answer counts")
    return required, "accepted", n, d, f"{float(100 * Fraction(n, d)):.4f}"


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Repeated field")
    return dict(pairs)


def replay(path):
    with path.open(encoding="utf-8") as f:
        for line, (key, prompt, options, row) in zip(f, cases(), strict=True):
            reply = json.loads(line, object_pairs_hook=unique)
            if (
                reply["id"] != key
                or reply["prompt"] != prompt
                or reply["finish"] != "stop"
            ):
                raise ValueError("Changed prompt or incomplete response for " + key)
            data = json.loads(reply["output"], object_pairs_hook=unique)
            if (
                not isinstance(data, dict)
                or set(data) != {"table"}
                or not isinstance(data["table"], str)
            ):
                raise ValueError("Expected one table choice")
            yield key, data["table"], *decision(data["table"], options, row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", type=Path, metavar="MODEL")
    parser.add_argument("--log", type=Path, default=HERE / "replies.jsonl")
    parser.add_argument(
        "--questions",
        action="store_true",
        help="Export only the supplier inputs as JSON lines",
    )
    args = parser.parse_args()
    if args.questions:
        for key, prompt, *_ in cases():
            print(json.dumps(dict(id=key, prompt=prompt)))
    else:
        if args.generate:
            generate(args.generate, args.log)
        results = list(replay(args.log))
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow("id choice required verdict fast answered pct".split())
        writer.writerows(results)
