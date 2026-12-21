"""Bound the relight pool at scene preparation and record the memory seen during tracing.

The automatic allowance is a planning estimate. Available memory is shared with other applications.
A process peak includes its earlier work and shared pages, so it cannot be summed across the pool.
"""
import os
import sys
import time

MB = 2 ** 20
# Large scenes measured up to about 21 GiB of aggregate private memory with eight workers.
# Budget 3 GiB per worker, reserving a quarter of remaining headroom for results and other work.
WORKER_MB = 3072


if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
                'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]

    class Status(ctypes.Structure):
        _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in (
                'ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile', 'ullTotalVirtual',
                'ullAvailVirtual', 'ullAvailExtendedVirtual')]


def peak():
    """Process peak working set and peak commit in MiB. Zero means unavailable."""
    try:
        if sys.platform == 'win32':
            counters = Counters()
            counters.cb = ctypes.sizeof(Counters)
            kernel, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
                return round(counters.PeakWorkingSetSize / MB), round(counters.PeakPagefileUsage / MB)
        else:
            import resource
            return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (MB if sys.platform == 'darwin' else 1024)), 0
    except (ImportError, OSError, AttributeError, ValueError):
        pass
    return 0, 0


def headroom():
    """Available MiB. An absent field is unknown. Zero is a measured shortage."""
    try:
        if sys.platform == 'win32':
            status = Status()
            status.dwLength = ctypes.sizeof(Status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return dict(physicalMB=status.ullAvailPhys // MB, commitMB=status.ullAvailPageFile // MB)
        else:
            available = os.sysconf('SC_AVPHYS_PAGES')
            if available >= 0:
                return dict(physicalMB=available * os.sysconf('SC_PAGE_SIZE') // MB)
    except (OSError, AttributeError, ValueError):
        pass
    return {}


def default_jobs(available=None):
    """Half the logical cores, capped by available physical memory and commit after opening the map."""
    if available is None:
        available = headroom()
    cores = (os.cpu_count() or 2) // 2
    room = min(available.values()) * 3 // (4 * WORKER_MB) if available else 2
    return max(1, min(cores, 16, room))


class PoolMemory:
    """Sample headroom when work completes. Report per-kind growth in process peaks, not per-job allocations."""

    def __init__(self, requested):
        self.start = headroom()
        self.minimum = self.start.copy()
        self.requested = requested
        self.limit = default_jobs(self.start) if requested is None else requested
        self.next_check = 0
        self.worker_commit = 0
        self.growth = {}

    def take(self, job, result):
        now = time.monotonic()
        if now >= self.next_check:
            for key, value in headroom().items():
                self.minimum[key] = min(self.minimum.get(key, value), value)
            self.next_check = now + 1
        self.worker_commit = max(self.worker_commit, result['peakCommit'])
        kind = 'shadow' if job[0] == 'shadow' else 'fresh' if job[3] else 'copy' if job[2] else 'existing'
        growth = result['peakGrowth']
        if kind not in self.growth or growth > self.growth[kind]['increaseMB']:
            path = job[4]['path'] if kind == 'shadow' else job[1]
            self.growth[kind] = dict(component=path, step=job[0], increaseMB=growth)

    def report(self):
        working, commit = peak()
        return dict(start=self.start, minimum=self.minimum, automatic=self.requested is None, limit=self.limit,
                    parentPeakMemoryMB=working, parentPeakCommitMB=commit, peakWorkerCommitMB=self.worker_commit,
                    largestWorkingSetPeakIncreases=self.growth)
