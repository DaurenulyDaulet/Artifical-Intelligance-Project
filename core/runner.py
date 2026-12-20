import json
import re
import subprocess
import time
import uuid


def run(src, suite, opts, cancel):
    name = "tenant-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "-i",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=160m,mode=1777",
        "--memory",
        f"{opts.memory}m",
        "--cpus",
        str(opts.cpu),
        "--pids-limit",
        "64",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user",
        "postgres",
        "tenant-lab:1",
    ]
    start = time.monotonic()
    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    data = json.dumps({"app.py": src, "test_suite.py": suite}).encode()
    try:
        while True:
            try:
                out = proc.communicate(data, timeout=0.4)[0].decode(errors="replace")[
                    -6000:
                ]
                break
            except subprocess.TimeoutExpired:
                data = None
                if cancel.is_set():
                    raise InterruptedError
                if time.monotonic() - start > opts.timeout:
                    return {"status": "TIMEOUT", "duration": opts.timeout, "exit": None}
    finally:
        if proc.poll() is None:
            subprocess.run(
                ["docker", "rm", "-f", name],
                check=False,
                capture_output=True,
                timeout=10,
            )
            proc.kill()
            proc.wait()
    counts = {
        k: int(m[1])
        if (m := re.search(r"(\d+) " + k + r"\b", out.splitlines()[-1] if out else ""))
        else 0
        for k in ("passed", "failed", "skipped", "error")
    }
    status = "INCONCLUSIVE"
    if proc.returncode == 0 and counts["passed"] and not counts["failed"]:
        status = "PASS"
    elif (
        proc.returncode == 1
        and counts["failed"] == 1
        and not counts["error"]
        and re.search(r"(?m)^E\s+AssertionError: TENANT_BOUNDARY$", out)
    ):
        status = "BOUNDARY"
    return dict(
        status=status,
        exit=proc.returncode,
        duration=round(time.monotonic() - start, 2),
        output=out,
        total=sum(counts.values()),
        **counts,
    )
