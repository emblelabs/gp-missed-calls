"""Build or run a portable, manual n8n workflow from aggregate GP phone counts.

Python 3.10+, standard library only. The workflow evaluates each row in n8n.
For usage and supported field formats run python3 run.py --help.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
VERSION = "2.50.20"
FIELDS = ("id", "code", "sep_missed", "sep_inbound", "oct_missed", "oct_inbound",
          "missed_source", "inbound_source")
START, SET, SPLIT = "Run the comparison", "Monthly counts", "One row per proposal"
CHECK, PASS, REVIEW = "Same practices and valid counts?", "Compare missed shares", "Hold for review"
FLOW_ID = "emblePracticeScope"

# Keep the conditions visible as separate rules in the n8n editor.
RULES = [
    "$json.missed_source === 'matched' && $json.inbound_source === 'matched'",
    "typeof $json.code === 'string' && $json.code.trim().length > 0",
    "Number.isSafeInteger($json.sep_inbound) && $json.sep_inbound > 0 && "
    "Number.isSafeInteger($json.sep_missed) && $json.sep_missed >= 0 && $json.sep_missed <= $json.sep_inbound",
    "Number.isSafeInteger($json.oct_inbound) && $json.oct_inbound > 0 && "
    "Number.isSafeInteger($json.oct_missed) && $json.oct_missed >= 0 && $json.oct_missed <= $json.oct_inbound",
    "Number.isSafeInteger($json.oct_missed * $json.sep_inbound) && "
    "Number.isSafeInteger($json.sep_missed * $json.oct_inbound)",
]
OCT = "($json.oct_missed * $json.sep_inbound)"
SEP = "($json.sep_missed * $json.oct_inbound)"
TREND = f"{OCT} > {SEP} ? 'up' : ({OCT} < {SEP} ? 'down' : 'same')"


def stable_id(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "https://emblelabs.com/tools/gp-phone-access#" + name))


def expr(text):
    return "={{ " + text + " }}"


def result_fields(decision, trend):
    return {"assignments": {"assignments": [
        {"id": stable_id(decision + "-" + key), "name": key, "value": val, "type": "string"}
        for key, val in [("id", expr("$json.id")), ("decision", decision), ("trend", trend)]
    ]}, "options": {}}


def node(name, kind, version, pos, params):
    return {"name": name, "type": "n8n-nodes-base." + kind, "typeVersion": version,
            "id": stable_id(name), "position": pos, "parameters": params}


def connection(*names):
    return {"main": [[{"node": name, "type": "main", "index": 0}] for name in names]}


def workflow(rows):
    conditions = {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict",
                              "version": 2},
                  "conditions": [{"id": stable_id(test), "leftValue": expr(test), "rightValue": "",
                                  "operator": {"type": "boolean", "operation": "true", "singleValue": True}}
                                 for test in RULES], "combinator": "and"}
    return {
        "name": "GP calls | Can we compare September and October?",
        "active": False,
        "nodes": [
            node(START, "manualTrigger", 1, [0, 240], {}),
            node(SET, "set", 3.4, [220, 240],
                 {"mode": "raw", "jsonOutput": json.dumps({"proposals": rows}, indent=2), "options": {}}),
            node(SPLIT, "splitOut", 1, [440, 240],
                 {"fieldToSplitOut": "proposals", "include": "noOtherFields", "options": {}}),
            node(CHECK, "if", 2.2, [680, 240], {"conditions": conditions, "options": {}}),
            node(PASS, "set", 3.4, [960, 120], result_fields("pass", expr(TREND))),
            node(REVIEW, "set", 3.4, [960, 400], result_fields("review", "")),
            node("Read first", "stickyNote", 1, [-40, -56],
                 {"width": 600, "height": 220, "color": 5,
                  "content": "## 01   Compare the same practices\nEmble Labs · England GP calls · Sep–Oct 2026\n\n"
                             "Click **Execute workflow** once. Open **Monthly counts** to inspect what changed "
                             "between proposals. Both missed and inbound calls must cover the same matched practices. "
                             "Only use public aggregates here."}),
            node("How to read the branches", "stickyNote", 1, [600, -140],
                 {"width": 530, "height": 218, "color": 4,
                  "content": "## 02   Read both outputs\n**Compare missed shares** shows October relative to "
                             "September. Compare the two fractions before rounding.\n\n"
                             "**Hold for review** leaves the trend empty if a source, area or count fails a check. "
                             "The labels come from the input. Verify them against the underlying records."}),
            node("Source and attribution", "stickyNote", 1, [-40, 470],
                 {"width": 600, "height": 180, "color": 7,
                  "content": "## Data source\n**Analyst**  Emble Labs\n\n"
                             "[Contains information from NHS England, licenced under the current version of the Open Government Licence.]"
                             "(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)"}),
        ],
        "connections": {START: connection(SET), SET: connection(SPLIT), SPLIT: connection(CHECK),
                        CHECK: connection(PASS, REVIEW)},
        "settings": {"executionOrder": "v1"},
    }


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        data = csv.DictReader(src, strict=True)
        if sorted(data.fieldnames or []) != sorted(FIELDS):
            raise ValueError("Expected the eight named input columns.")
        rows, ids = [], set()
        for row in data:
            if None in row or None in row.values():
                raise ValueError(f"Wrong field count at line {data.line_num}.")
            if not row["id"].strip() or row["id"] in ids:
                raise ValueError("Each proposal needs a unique, nonempty id.")
            ids.add(row["id"])
            for key in FIELDS[2:6]:
                # Parse integer tokens only. Preserve malformed values so n8n routes them to review.
                if re.fullmatch(r"-?[0-9]+", row[key]) and len(row[key]) <= 17:
                    number = int(row[key])
                    if abs(number) <= 2**53 - 1:
                        row[key] = number
            rows.append(row)
    if not rows:
        raise ValueError("Expected at least one proposal.")
    return rows


def parse(raw, inputs):
    lines = raw.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "{")
    result = json.JSONDecoder().raw_decode("\n".join(lines[start:]))[0]
    if result.get("status") != "success" or not result.get("finished") or result.get("mode") != "cli":
        raise ValueError("Incomplete n8n run.")
    runs = result["data"]["resultData"]["runData"]

    def output(name, port=0):
        execution, = runs[name]
        if execution["executionStatus"] != "success":
            raise ValueError("Failed node " + name)
        return [item["json"] for item in execution["data"]["main"][port]]

    if output(SPLIT) != inputs:
        raise ValueError("Split output differs from input.")
    by_id = {}
    for port, name, decision in ((0, PASS, "pass"), (1, REVIEW, "review")):
        routed = output(CHECK, port)
        records = output(name) if name in runs else []
        if [r["id"] for r in routed] != [r["id"] for r in records]:
            raise ValueError("A branch dropped or changed an ID.")
        for row in records:
            if (set(row) != {"id", "decision", "trend"} or row["id"] in by_id
                    or row["decision"] != decision
                    or row["trend"] not in (("up", "down", "same") if port == 0 else ("",))):
                raise ValueError("Unexpected result format.")
            by_id[row["id"]] = row
    if set(by_id) != {r["id"] for r in inputs}:
        raise ValueError("Outputs do not account for every input.")
    return [by_id[r["id"]] for r in inputs]


def execute(flow, rows, binary):
    found = shutil.which(binary)
    if not found:
        raise ValueError("Supply the n8n CLI using --n8n.")
    cli = [str(Path(found).absolute())]
    if sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").exists():
        cli = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] + cli
    with tempfile.TemporaryDirectory(prefix="matched-gp-") as temp:
        base = str(Path(temp).resolve())
        env = dict(PATH=os.environ["PATH"], HOME=base, TMPDIR=base, N8N_USER_FOLDER=base,
                   N8N_DIAGNOSTICS_ENABLED="false", N8N_VERSION_NOTIFICATIONS_ENABLED="false",
                   N8N_TEMPLATES_ENABLED="false", N8N_PERSONALIZATION_ENABLED="false",
                   N8N_COMMUNITY_PACKAGES_ENABLED="false", N8N_LOG_LEVEL="info",
                   N8N_LISTEN_ADDRESS="127.0.0.1", N8N_EXPRESSION_ENGINE="quickjs",
                   # Prevent the broker from binding a port. No code node or sandbox service is used.
                   N8N_CODE_TASKS_BACKEND="sandbox", N8N_CODE_SANDBOX_URL="http://127.0.0.1:1",
                   N8N_CODE_SANDBOX_API_KEY="unused")

        def call(*args):
            proc = subprocess.run(cli + list(args), cwd=base, env=env, timeout=180,
                                  stdout=subprocess.PIPE, text=True)
            if proc.returncode:
                raise RuntimeError(f"n8n {args[0]} failed: {proc.stdout[-850:]}")
            return proc.stdout

        if call("--version").strip() != VERSION:
            raise ValueError("Use n8n " + VERSION)
        payload = dict(flow, id=FLOW_ID)
        Path(base, "flow.json").write_text(json.dumps([payload]), encoding="utf-8")
        call("import:workflow", "--input=flow.json")
        return parse(call("execute", "--id=" + FLOW_ID, "--rawOutput"), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV with " + ", ".join(FIELDS))
    parser.add_argument("--n8n", default="n8n", help="Path to n8n " + VERSION)
    parser.add_argument("--build", type=Path, help="Write an inactive workflow with this fixture instead of running.")
    args = parser.parse_args()
    rows = read_rows(args.input)
    flow = workflow(rows)
    if args.build:
        args.build.write_text(json.dumps(flow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return
    records = execute(flow, rows, args.n8n)
    writer = csv.DictWriter(sys.stdout, fieldnames=["id", "decision", "trend"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)


if __name__ == "__main__":
    main()
