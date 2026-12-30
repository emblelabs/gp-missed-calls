"""Replay three fictional collections through the official R4 CLI and the desk check."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent
FIXTURE = BASE.parent / "skills/fhir-referral-handoff/references/referrals.json"
FIXTURE_HASH = "c0b099d4fc485fa4b0b472e4b4e23caf233335ca24b1f69d6c960440187f131a"
JAR_HASH = "db028266d7aab261abd72b586aa24e9846600e67f5337439d04a1e2d312ba4ec"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def validate(jar, data, work, offline, case):
    source = work / (case + ".json")
    outcome = work / (case + "-outcome.json")
    source.write_bytes(data)
    cmd = ["java", "-Xmx1800m", "-jar", str(jar), str(source),
           "-version", "4.0.1", "-tx", "n/a", "-output", str(outcome)]
    if offline:
        cmd.append("-no-http-access")
    run = subprocess.run(cmd, capture_output=True, timeout=300)
    require(outcome.is_file(), case + " validator produced no result. Check Java and the R4 package cache.")
    body = json.loads(outcome.read_bytes())
    require(body["resourceType"] == "OperationOutcome", "Expected an OperationOutcome.")
    issues = body["issue"]
    errors = [i for i in issues if i["severity"] in ("fatal", "error")]
    warnings = [i for i in issues if i["severity"] == "warning"]
    missing = case == "missing-status"
    require(run.returncode == int(missing) and len(errors) == int(missing),
            case + " unexpected validator error count or exit code.")
    if missing:
        require("ServiceRequest.status" in errors[0]["details"]["text"],
                "Expected the missing ServiceRequest.status error.")
    require(len(warnings) == 33 and all("dom-6" in w["details"]["text"] for w in warnings),
            "Expected one dom-6 narrative warning for each of 33 resources.")
    desk = subprocess.run(["node", "check.mjs", str(source)], cwd=BASE,
                          capture_output=True, timeout=30)
    if case == "original":
        require(desk.returncode == 0 and desk.stdout == (BASE / "result.json").read_bytes(),
                "The original review changed.")
        review = json.loads(desk.stdout)
        decision = {"passed": review["passed"], "review": review["records"] - review["passed"]}
    else:
        require(desk.returncode == 2 and not desk.stdout and desk.stderr.startswith(b"Inconclusive."),
                case + " should withhold the entire report.")
        if not missing:
            require(b"Unsupported negative request" in desk.stderr, "Expected the negation guard.")
        decision = "inconclusive"
    return {"case": case, "inputSHA256": hashlib.sha256(data).hexdigest(),
            "r4Errors": len(errors), "r4NarrativeWarnings": len(warnings),
            "deskExit": desk.returncode, "deskResult": decision}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path, help="HL7 validator_cli.jar 7.0.11")
    parser.add_argument("--offline", action="store_true", help="Use an existing R4 package cache")
    args = parser.parse_args()
    raw = FIXTURE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == FIXTURE_HASH, "Only the published synthetic fixture is allowed.")
    with args.jar.open("rb") as handle:
        require(hashlib.file_digest(handle, "sha256").hexdigest() == JAR_HASH, "Validator checksum mismatch.")
    results = []
    with tempfile.TemporaryDirectory() as path:
        for case in ("original", "do-not-perform", "missing-status"):
            data = raw
            if case != "original":
                bundle = json.loads(raw)
                request, = [e["resource"] for e in bundle["entry"]
                            if e["resource"]["resourceType"] == "ServiceRequest" and e["resource"]["id"] == "r1"]
                if case == "do-not-perform":
                    request["doNotPerform"] = True
                else:
                    del request["status"]
                data = (json.dumps(bundle, indent=2) + "\n").encode()
            results.append(validate(args.jar.resolve(), data, Path(path), args.offline, case))
    print(json.dumps({"validator": "7.0.11", "validatorSHA256": JAR_HASH, "fhir": "4.0.1",
                      "terminologyServer": False, "results": results}, indent=2))


if __name__ == "__main__":
    main()
