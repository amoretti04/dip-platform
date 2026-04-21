from packages.common.src.locks import InMemoryLockManager, SourceBusyError

def test_in_memory_lock_prevents_parallel_same_source_runs():
    manager = InMemoryLockManager()
    with manager.source_lock("source-a"):
        try:
            with manager.source_lock("source-a"):
                raise AssertionError("lock should not be acquired twice")
        except SourceBusyError:
            pass
