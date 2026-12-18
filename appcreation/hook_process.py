"""Contain each hook and stop its child processes before returning control."""
from contextlib import contextmanager
import os
import json
import signal
import subprocess
import time
import uuid


def windows_kernel():
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.OpenJobObjectW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel


def require_stopped(marker):
    if not marker.exists():
        return
    identity = json.loads(marker.read_text(encoding="utf-8"))
    if os.name == "nt":
        import ctypes

        kernel = windows_kernel()
        job = kernel.OpenJobObjectW(0x0004, False, identity["job"])  # JOB_OBJECT_QUERY
        if job:
            kernel.CloseHandle(job)
            raise RuntimeError("The previous Windows hook job is still closing. Retry recovery after it stops.")
        if ctypes.get_last_error() != 2:  # ERROR_FILE_NOT_FOUND
            raise RuntimeError("Could not verify the previous Windows hook job stopped")
    else:
        try:
            os.killpg(identity["pgid"], 0)
        except ProcessLookupError:
            pass
        except PermissionError as exc:
            raise RuntimeError("Could not verify the earlier hook process group stopped") from exc
        else:
            raise RuntimeError("The previous hook process group is still present. Stop it before recovery.")
    marker.unlink()


@contextmanager
def windows_job(process, name):
    import ctypes
    from ctypes import wintypes

    kernel = windows_kernel()
    kernel.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID]

    class Accounting(ctypes.Structure):
        _fields_ = [("times", ctypes.c_longlong * 4), ("page_faults", wintypes.DWORD),
                    ("total", wintypes.DWORD), ("active", wintypes.DWORD), ("terminated", wintypes.DWORD)]

    class BasicLimits(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                    ("flags", wintypes.DWORD), ("min_working_set", ctypes.c_size_t),
                    ("max_working_set", ctypes.c_size_t), ("active_process_limit", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority_class", wintypes.DWORD),
                    ("scheduling_class", wintypes.DWORD)]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [("basic", BasicLimits), ("io_counters", ctypes.c_ulonglong * 6),
                    ("memory_limits", ctypes.c_size_t * 4)]

    job = kernel.CreateJobObjectW(None, name)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        # The bootstrap is waiting for stdin. No project code has started.
        if not kernel.AssignProcessToJobObject(job, int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield
        finally:
            if not kernel.TerminateJobObject(job, 1):
                raise RuntimeError("Could not terminate the hook process tree") from ctypes.WinError(ctypes.get_last_error())
            counts = Accounting()
            deadline = time.monotonic() + 10
            while True:
                if not kernel.QueryInformationJobObject(job, 1, ctypes.byref(counts), ctypes.sizeof(counts), None):
                    raise RuntimeError("Could not verify hook process termination") from ctypes.WinError(ctypes.get_last_error())
                if not counts.active:
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError("Could not confirm hook process termination")
                time.sleep(0.02)
    finally:
        kernel.CloseHandle(job)


@contextmanager
def posix_group(process):
    try:
        yield
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError as exc:
            raise RuntimeError("Could not terminate the hook process group") from exc


def run_hook(argv, *, cwd, env, timeout, marker):
    windows = os.name == "nt"
    require_stopped(marker)
    with subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE,
                          start_new_session=not windows) as process:
        name = f"Local\\AppCreation-{uuid.uuid4().hex}"
        contain = windows_job(process, name) if windows else posix_group(process)
        try:
            timed_out = None
            with contain:
                # Persist the identity before the bootstrap can run project code.
                pending = marker.with_suffix(".pending")
                with pending.open("w", encoding="utf-8") as stream:
                    json.dump({"job": name} if windows else {"pgid": process.pid}, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                pending.replace(marker)
                try:
                    process.communicate(b"1", timeout=timeout)
                except subprocess.TimeoutExpired as exc:
                    timed_out = exc
            marker.unlink()
            if timed_out:
                raise timed_out
            return process.returncode
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
