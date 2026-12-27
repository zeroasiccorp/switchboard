# This code is licensed under Apache License 2.0 (see LICENSE for details)

import subprocess
import sys

import pytest

from switchboard import ProcessCollection


@pytest.fixture
def start_process():
    processes = []

    def start(exited=False):
        if exited:
            command = 'pass'
        else:
            # Install the handler before reporting readiness, so the SIGINT
            # test cannot race Python interpreter startup.
            command = ('import signal, sys, time; '
                'signal.signal(signal.SIGINT, lambda *_: sys.exit(0)); '
                'print("ready", flush=True); time.sleep(60)')
        process = subprocess.Popen([sys.executable, '-c', command],
            stdout=subprocess.PIPE, text=True)
        processes.append(process)
        if exited:
            process.wait(timeout=5)
        else:
            assert process.stdout.readline().strip() == 'ready'
        return process

    yield start

    for process in processes:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        process.stdout.close()


@pytest.mark.parametrize('use_sigint', [False, True])
def test_terminate_skips_exited_process(start_process, use_sigint):
    collection = ProcessCollection()
    collection.add(start_process(exited=True))
    running = [start_process(), start_process()]
    for process in running:
        collection.add(process)

    collection.terminate(use_sigint=use_sigint)

    for process in running:
        process.wait(timeout=2)


def test_terminate_signals_all_running_processes(start_process):
    collection = ProcessCollection()
    running = [start_process(), start_process(), start_process()]
    for process in running:
        collection.add(process)

    collection.terminate(use_sigint=True)

    for process in running:
        assert process.wait(timeout=2) == 0


def test_terminate_nested_collections(start_process):
    nested = ProcessCollection()
    running = [start_process(), start_process()]
    nested.add(start_process(exited=True))
    nested.add(running[0])
    collection = ProcessCollection()
    collection.add(nested)
    collection.add(running[1])

    collection.terminate(use_sigint=True)

    for process in running:
        assert process.wait(timeout=2) == 0
