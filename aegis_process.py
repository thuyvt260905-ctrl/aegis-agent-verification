"""Best-effort process-tree cleanup and minimal inherited environment."""
import os
import signal
import subprocess
import threading
import hashlib
import time

ENV_KEYS = {"PATH","SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","TEMP","TMP","TMPDIR",
            "LANG","LC_ALL","LC_CTYPE","TZ","USERPROFILE","HOME","HOMEDRIVE","HOMEPATH",
            "APPDATA","LOCALAPPDATA","PROGRAMDATA","PROGRAMFILES","PROGRAMFILES(X86)"}

def clean_env():
    result = {}
    for key in sorted(ENV_KEYS):
        value = os.getenv(key)
        if value is not None:
            result[key] = value
    result["PYTHONDONTWRITEBYTECODE"] = "1"
    return result

class Tree:
    def __init__(self, proc):
        self.proc = proc
        self.job = None
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes as w
            class Basic(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags",w.DWORD),("MinimumWorkingSetSize",ctypes.c_size_t),("MaximumWorkingSetSize",ctypes.c_size_t),
                    ("ActiveProcessLimit",w.DWORD),("Affinity",ctypes.c_size_t),("PriorityClass",w.DWORD),("SchedulingClass",w.DWORD)]
            class IO(ctypes.Structure):
                _fields_ = [(k,ctypes.c_ulonglong) for k in ("ReadOperationCount","WriteOperationCount","OtherOperationCount","ReadTransferCount","WriteTransferCount","OtherTransferCount")]
            class Extended(ctypes.Structure):
                _fields_ = [("BasicLimitInformation",Basic),("IoInfo",IO),("ProcessMemoryLimit",ctypes.c_size_t),
                    ("JobMemoryLimit",ctypes.c_size_t),("PeakProcessMemoryUsed",ctypes.c_size_t),("PeakJobMemoryUsed",ctypes.c_size_t)]
            k = ctypes.WinDLL("kernel32", use_last_error=True)
            k.CreateJobObjectW.argtypes = [ctypes.c_void_p,w.LPCWSTR]
            k.CreateJobObjectW.restype = w.HANDLE
            k.SetInformationJobObject.argtypes = [w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD]
            k.SetInformationJobObject.restype = w.BOOL
            k.AssignProcessToJobObject.argtypes = [w.HANDLE,w.HANDLE]
            k.AssignProcessToJobObject.restype = w.BOOL
            k.CloseHandle.argtypes = [w.HANDLE]
            k.CloseHandle.restype = w.BOOL
            job = k.CreateJobObjectW(None,None)
            if not job:
                raise OSError("cannot create process job")
            limits = Extended()
            limits.BasicLimitInformation.LimitFlags = 0x2000
            if not k.SetInformationJobObject(job,9,ctypes.byref(limits),ctypes.sizeof(limits)):
                k.CloseHandle(job)
                raise OSError("cannot configure process job")
            if not k.AssignProcessToJobObject(job, int(proc._handle)):
                k.CloseHandle(job)
                # Assignment may race with a short-lived process exiting.
                try:
                    proc.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    raise OSError("cannot contain process tree")
                return
            self.job = job
            self.kernel = k

    def close(self):
        if os.name == "nt":
            if self.job:
                self.kernel.CloseHandle(self.job)
                self.job = None
        else:
            try:
                os.killpg(self.proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
        # Job termination is asynchronous. Wait before trying to kill again.
        try:
            self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            terminate_direct(self.proc)

def terminate_direct(proc):
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            # An exit can race with TerminateProcess. Still wait for termination.
            pass
    proc.wait(timeout=5)

def execute(command, cwd, timeout, limit):
    start = time.monotonic()
    digest = hashlib.sha256()
    exceeded = threading.Event()
    read_error = threading.Event()
    finished = threading.Event()
    proc = None
    tree = None
    thread = None
    status,code = "error",None
    try:
        proc = subprocess.Popen(command,cwd=cwd,env=clean_env(),stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,shell=False,
                    start_new_session=(os.name != "nt"))
        tree = Tree(proc)
        def reader():
            count = 0
            try:
                while chunk := proc.stdout.read1(65536):
                    count += len(chunk)
                    if count > limit:
                        exceeded.set()
                        break
                    digest.update(chunk)
            except (OSError, ValueError):
                read_error.set()
            finally:
                finished.set()
        thread = threading.Thread(target=reader,daemon=True)
        thread.start()
        deadline = start + timeout
        while proc.poll() is None:
            if exceeded.is_set() or read_error.is_set():
                break
            if time.monotonic() >= deadline:
                status = "timeout"
                break
            time.sleep(0.01)
        else:
            code = proc.returncode
            status = "passed" if code == 0 else "failed"
    except (OSError, ValueError, subprocess.SubprocessError):
        status,code = "error",None
    finally:
        if proc is not None:
            try:
                if tree:
                    tree.close()
                else:
                    terminate_direct(proc)
            except (OSError, subprocess.SubprocessError):
                status,code = "error",None
            if thread:
                if not finished.wait(2):
                    status,code = "error",None
                else:
                    thread.join()
                    proc.stdout.close()
            elif proc.stdout:
                proc.stdout.close()
    if exceeded.is_set() or read_error.is_set():
        status,code = "error",None
    return status,code,digest.hexdigest() if finished.is_set() and not exceeded.is_set() and not read_error.is_set() else hashlib.sha256(b"").hexdigest()
