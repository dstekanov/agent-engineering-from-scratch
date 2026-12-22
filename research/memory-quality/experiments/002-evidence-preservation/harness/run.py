#!/usr/bin/env python3
"""Run stock X-Ray against independent Kubernetes envtest stores."""

import argparse
import base64
import concurrent.futures
import datetime
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time


EXPERIMENT = Path(__file__).resolve().parents[1]


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def wait_for(process, predicate, label):
    for _ in range(300):
        if process.poll() is not None:
            raise RuntimeError(f"{label} exited ({process.returncode})")
        if predicate():
            return
        time.sleep(0.1)
    raise TimeoutError(label)


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def ports():
    with socket.socket() as http, socket.socket() as mcp:
        http.bind(("127.0.0.1", 0))
        mcp.bind(("127.0.0.1", 0))
        return http.getsockname()[1], mcp.getsockname()[1]


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            return True
    except OSError:
        return False


def cluster_control(kube, env, out):
    """Controlled administrative replacement after Native E07 has completed."""
    def kubectl(*argv, request=None):
        return subprocess.run(["kubectl", "--kubeconfig", kube, "-n", "xray", *argv],
                              input=request, text=True, capture_output=True, timeout=10, env=env)

    def read(name):
        if name:
            result = kubectl("get", "memorycell", name, "-o", "json")
        else:
            result = kubectl("get", "memorycells", "-o", "json")
        result.check_returncode()
        value = json.loads(result.stdout)
        if not name:
            value = next(c for c in value["items"] if c["spec"]["id"] == "c1")
        return value

    with out.open("x") as trace:
        def record(step, **row):
            trace.write(json.dumps({"step": step, "at": timestamp(), **row}) + "\n")
            trace.flush()

        def replace(step, snapshot, refs):
            snapshot = json.loads(json.dumps(snapshot))
            snapshot["spec"]["evidenceRefs"] = refs
            request = json.dumps(snapshot)
            result = kubectl("replace", "-f", "-", "-o", "json", request=request)
            record(step, request_body=request, response_body=result.stdout,
                   stderr=result.stderr, exit_code=result.returncode)
            return result

        original = read(None)
        name = original["metadata"]["name"]
        record("original", response=original)
        replace("write_a", original, ["e1","e2"]).check_returncode()
        record("after_a", response=read(name))
        stale = replace("stale_b", original, ["e1","e3"])
        record("after_stale", response=read(name))
        if not stale.returncode or "Conflict" not in stale.stderr:
            raise RuntimeError("expected Kubernetes version conflict")
        fresh = read(name)
        record("fresh_b", response=fresh)
        replace("retry_b", fresh, sorted(set(fresh["spec"]["evidenceRefs"]) | {"e3"})).check_returncode()
        record("after_retry", response=read(name))



def run_one(args, arm, index, dedup, fixture_sha, labels_sha):
    out = args.output / f"{arm}-r{index}"
    out.mkdir()
    runtime = args.runtime / out.name
    runtime.mkdir()
    (runtime / "config").mkdir()
    (runtime / "config/crd").symlink_to(args.source / "config/crd", target_is_directory=True)
    kube = runtime / ".devenv/kubeconfig"
    http, mcp = ports()
    dev = ["devenv"]
    server = [
        "xray", "--dev", "--namespace=xray", "--kubeconfig=.devenv/kubeconfig",
        f"--http-address=127.0.0.1:{http}", f"--mcp-address=127.0.0.1:{mcp}",
        "--metrics-address=", "--mcp-token-secret=xray-mcp-token", "--mcp-oauth=false",
        "--ui=false", "--search-recall-shaping=true",
        f"--memory-write-dedup={str(dedup).lower()}",
        "--embedding-endpoint=", "--gcp-project=", "--gemini-api-key=", "--mental-maps-dir=",
    ]
    harness = [
        "oss002", "--arm", arm, "--url", f"http://127.0.0.1:{mcp}/mcp",
        "--kubeconfig", ".devenv/kubeconfig", "--fixture", "fixture.json",
    ]
    (runtime / "fixture.json").symlink_to(EXPERIMENT / "datasets/fixture.json")
    phases = ["main", "post-restart"] if arm == "E10" else ["main"]
    manifest = {
        "arm": arm, "repetition": index, "started_at": timestamp(),
        "fixture_sha256": fixture_sha, "labels_sha256": labels_sha,
        "source_commit": args.commit, "xray_sha256": args.xray_sha256,
        "xray_argv": server, "envtest_argv": dev, "harness_argv": harness,
        "runtime": "fresh envtest, xray namespace", "phases": [],
    }
    env = {
        "PATH": os.environ["PATH"], "HOME": str(runtime), "TMPDIR": "/tmp",
        "KUBEBUILDER_ASSETS": str(args.assets), "GOGC": "100",
    }
    with (runtime / "devenv.log").open("w") as devlog:
        control = subprocess.Popen([args.bin / dev[0]], cwd=runtime, env=env,
                                   stdout=devlog, stderr=subprocess.STDOUT)
        try:
            wait_for(control, lambda: "MCP token secret ready" in
                     (runtime / "devenv.log").read_text(), "envtest bootstrap")
            value = subprocess.check_output([
                "kubectl", "--kubeconfig", kube, "-n", "xray",
                "get", "secret", "xray-mcp-token", "-o", "jsonpath={.data.token}",
            ], env=env, timeout=10)
            token = base64.b64decode(value).decode()
            for phase in phases:
                trace = out / f"{phase}.jsonl"
                with (runtime / f"xray-{phase}.log").open("w") as serverlog:
                    process = subprocess.Popen([args.bin / server[0], *server[1:]], cwd=runtime,
                                               stdout=serverlog, stderr=subprocess.STDOUT, env=env)
                    try:
                        wait_for(process, lambda: listening(mcp), "X-Ray Native listener")
                        # The MCP listener can bind before the startup SeedAll supplies persisted cells.
                        if phase == "post-restart":
                            time.sleep(1)
                        cmd = [*harness[1:], "--out", str(trace), "--phase", phase]
                        with (runtime / f"harness-{phase}.log").open("w") as hlog:
                            completed = subprocess.run([args.bin / harness[0], *cmd], cwd=runtime,
                                                       env={**env, "OSS002_MCP_TOKEN": token},
                                                       stdout=hlog, stderr=subprocess.STDOUT, timeout=90)
                        manifest["phases"].append({
                            "name": phase, "trace": trace.name, "exit_code": completed.returncode,
                            "sha256": digest(trace) if trace.exists() else None,
                        })
                        if completed.returncode:
                            raise RuntimeError(f"{phase} harness exited ({completed.returncode})")
                        if args.cluster_control:
                            control_trace = out / "cluster-control.jsonl"
                            cluster_control(kube, env, control_trace)
                            manifest["cluster_control"] = {"trace": control_trace.name,
                                                           "sha256": digest(control_trace)}
                    finally:
                        stop(process)
            manifest["status"] = "COMPLETE"
        except (RuntimeError, TimeoutError, subprocess.SubprocessError, OSError) as error:
            # Keep diagnostic logs alongside the isolated runtime. Manifest records only safe categories.
            manifest["status"] = "INCOMPLETE"
            manifest["failure_type"] = type(error).__name__
            if type(error) in (RuntimeError, TimeoutError):
                manifest["failure"] = str(error)
        finally:
            stop(control)
    manifest["ended_at"] = timestamp()
    with (out / "manifest.json").open("x") as file:
        json.dump(manifest, file, indent=2)
        file.write("\n")
    return out.name, manifest["status"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "bin", "assets", "output", "runtime"):
        parser.add_argument(f"--{name}", type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--arm", action="append")
    parser.add_argument("--cluster-control", action="store_true",
                        help="supplemental admin control, valid only with --arm E07")
    parser.add_argument("--repeat", type=int, action="append")
    args = parser.parse_args()
    if args.cluster_control and args.arm != ["E07"]:
        parser.error("--cluster-control requires --arm E07")

    frozen = EXPERIMENT / "datasets"
    for line in (frozen / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split()
        if digest(EXPERIMENT / name) != expected:
            raise ValueError(f"Frozen fixture mismatch: {name}")
    fixture_sha = digest(frozen / "fixture.json")
    labels_sha = digest(frozen / "labels.json")
    labels = json.loads((frozen / "labels.json").read_text())
    args.commit = subprocess.check_output(["git", "-C", args.source, "rev-parse", "HEAD"], text=True).strip()
    if args.commit != "e4ebc41c3038546d8960fd8a810e82f60b12aaae":
        raise ValueError("Use the recorded v2.19.3 commit")
    if subprocess.check_output(["git", "-C", args.source, "status", "--porcelain"]):
        raise ValueError("Upstream checkout must be clean")
    args.xray_sha256 = digest(args.bin / "xray")
    args.runtime.mkdir()
    args.output.mkdir()
    jobs = [
        (arm, index, labels["cases"][arm]["dedup"])
        for arm in (args.arm or labels["cases"])
        for index in (args.repeat or range(1, labels["repetitions_per_arm"] + 1))
    ]
    failed = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_one, args, *job, fixture_sha, labels_sha) for job in jobs]
        for future in concurrent.futures.as_completed(futures):
            name, status = future.result()
            print(name, status, flush=True)
            failed |= status != "COMPLETE"
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
