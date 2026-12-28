"""Read-only WSL2 clock comparison. Run with python3 -I -B -S check.py."""
import os
import platform
import select
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

PS = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::ASCII
$f = [Diagnostics.Stopwatch]::Frequency
for ($i=0; $i -lt 76; $i++) {
    if ([Console]::ReadLine() -ne 'clock') { exit 3 }
    $q = [Diagnostics.Stopwatch]::GetTimestamp()
    $u = [DateTime]::UtcNow.Ticks
    [Console]::WriteLine("$i $q $f $u")
    [Console]::Out.Flush()
}
"""


class Sample(NamedTuple):
    count: int
    frequency: int
    utc_ns: int
    guest: tuple
    latency_ns: int


def stamp():
    return (time.perf_counter_ns(), time.monotonic_ns(),
            time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW), time.time_ns())


def sample(proc, index):
    start = stamp()
    proc.stdin.write(b"clock\r\n")
    proc.stdin.flush()
    data = b""
    while b"\n" not in data:
        if not select.select([proc.stdout], [], [], 12)[0]:
            raise ValueError("Windows response timed out")
        part = os.read(proc.stdout.fileno(), 256)
        if not part or len(data) + len(part) > 256:
            raise ValueError("Incomplete or oversized Windows response")
        data += part
    stop = stamp()
    seq, count, frequency, utc = map(int, data.split())
    if seq != index or frequency <= 0 or count < 0 or utc <= 0:
        raise ValueError("Invalid Windows clock record")
    midpoint = tuple((a + b) // 2 for a, b in zip(start, stop))
    return Sample(count, frequency, (utc - 621355968000000000) * 100,
                  midpoint, stop[2] - start[2])


def assess(rows):
    if len(rows) != 25 or len({r.frequency for r in rows}) != 1:
        raise ValueError("Incomplete series or changed Windows frequency")
    if any(r.latency_ns < 0 for r in rows):
        raise ValueError("Negative round trip")
    worst = steps = 0
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        elapsed = (b.count - a.count) / a.frequency
        if not 7 < elapsed < 14:
            raise ValueError("Interrupted sampling interval")
        if i >= 12:
            delta = [y - x for x, y in zip(a.guest, b.guest)]
            worst = max(worst, *(abs(d / 1e9 / elapsed - 1) for d in delta[:3]))
            steps += abs(delta[3] - delta[1]) > 20_000_000
    tail = rows[12:]
    offset = max(abs(r.guest[3] - r.utc_ns) for r in tail) / 1e6
    latency = max(r.latency_ns for r in tail) / 1e6
    host = (tail[-1].count - tail[0].count) / tail[0].frequency
    perf, mono, raw = [(tail[-1].guest[j] - tail[0].guest[j]) / 1e9 for j in range(3)]
    print(f"Windows {host:.6f}s | perf {perf:.6f}s | mono {mono:.6f}s | raw {raw:.6f}s")
    print(f"Python perf rate error {perf/host-1:+.6%} | worst interval {worst:.6%}")
    print(f"Max UTC offset {offset:.3f} ms | max selected round trip {latency:.3f} ms")
    print(f"UTC minus monotonic changes over 20 ms: {steps}")
    if latency > 10:
        raise ValueError("Round trip too long for reliable comparison")
    return worst <= .001 and offset <= 100 and steps == 0


def context():
    print("Kernel", platform.release(), "| Python", platform.python_version())
    for name in ("perf_counter", "monotonic"):
        print(name, time.get_clock_info(name).implementation)
    try:
        flag = Path("/sys/module/hv_utils/parameters/timesync_implicit").read_text().strip()
    except OSError:
        flag = "unknown"
    print("Hyper-V implicit sync:", flag)
    try:
        result = subprocess.run(
            ["/usr/bin/systemctl", "show", "systemd-timesyncd.service",
             "--property=ActiveState,UnitFileState", "--no-pager"],
            timeout=5, capture_output=True, text=True, check=True)
        print("systemd-timesyncd:", " ".join(result.stdout.split()) or "unknown")
    except (OSError, subprocess.SubprocessError):
        print("systemd-timesyncd: unknown")


def main():
    if "microsoft-standard-wsl2" not in platform.release().lower() or not os.access(PS, os.X_OK):
        raise ValueError("Requires WSL2 and Windows PowerShell under /mnt/c")
    context()
    print("Keep awake for about four minutes. First 12 intervals settle, final 12 count.")
    rows = []
    with subprocess.Popen([PS, "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            sample(proc, 0)  # discard startup
            for i in range(25):
                if i:
                    time.sleep(10)
                group = [sample(proc, 1 + 3*i + j) for j in range(3)]
                rows.append(min(group, key=lambda r: r.latency_ns))
                print(f"Sample {i+1}/25", flush=True)
            if proc.wait(timeout=12):
                raise ValueError("Windows helper failed")
        finally:
            if proc.poll() is None:
                proc.kill()
    passed = assess(rows)
    print("PASS within sampled limits" if passed else "REVIEW clock disagreement")
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        print("INCONCLUSIVE", str(exc) or "Interrupted", file=sys.stderr)
        sys.exit(2)
