"""Local wall-clock supervisor. Launch the study only after process containment."""

from __future__ import annotations

import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def windows_job(process):
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [
            ("user", ctypes.c_int64),
            ("job", ctypes.c_int64),
            ("flags", w.DWORD),
            ("min", ctypes.c_size_t),
            ("max", ctypes.c_size_t),
            ("count", w.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", w.DWORD),
            ("schedule", w.DWORD),
        ]

    class Limits(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    def function(name, result, *arguments):
        fn = getattr(kernel, name)
        fn.restype, fn.argtypes = result, arguments
        return fn

    create = function("CreateJobObjectW", w.HANDLE, w.LPVOID, w.LPCWSTR)
    close = function("CloseHandle", w.BOOL, w.HANDLE)
    setup = function("SetInformationJobObject", w.BOOL, w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD)
    attach = function("AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)
    job = create(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = Limits()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not setup(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not attach(
        job, int(process._handle)
    ):
        error = ctypes.get_last_error()
        close(job)
        raise ctypes.WinError(error)
    return lambda: close(job)


def measure(pid):
    try:
        import psutil
    except ImportError:
        return None
    try:
        group = psutil.Process(pid).children(recursive=True)
        sizes = [p.memory_info().rss for p in group]
        return sum(sizes) if sizes else None
    except (OSError, psutil.Error):
        return None


def supervise(command, root, log, seconds, env, start, on_start):
    """Run a trusted command with a wall limit. The wrapper waits on a private pipe."""
    args = [sys.executable, "-I", str(Path(__file__).resolve()), *command]
    proc = None
    close = None
    peak = None
    result = {"returncode": None, "status": "timeout", "sampled_peak_rss_bytes": None}
    try:
        with log.open("xb") as output:
            proc = subprocess.Popen(
                args,
                cwd=root,
                stdin=subprocess.PIPE,
                stdout=output,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=os.name != "nt",
            )
            if os.name == "nt":
                close = windows_job(proc)
            on_start(proc.pid)
            if time.monotonic() - start < seconds:
                proc.stdin.write(b"go\n")
                proc.stdin.close()
            while (left := seconds - (time.monotonic() - start)) > 0:
                try:
                    code = proc.wait(timeout=min(0.15, left))
                    result.update(status="ok" if code == 0 else "failed", returncode=code)
                    break
                except subprocess.TimeoutExpired:
                    if seconds - (time.monotonic() - start) <= 0.05:
                        continue
                    sample = measure(proc.pid)
                    if sample is not None:
                        peak = max(peak or 0, sample)
    finally:
        if proc is not None:
            if close:
                close()
            elif os.name != "nt":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            elif proc.poll() is None:
                proc.kill()
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            proc.wait(timeout=10)
    result["sampled_peak_rss_bytes"] = peak
    return result


if __name__ == "__main__":
    if sys.stdin.buffer.readline() != b"go\n":
        sys.exit(125)
    sys.exit(subprocess.call(sys.argv[1:], stdin=subprocess.DEVNULL))
