"""Tests for starting RawPythonShell and MsgPythonShell in a real terminal.

The helper Python interpreter is started in a pseudo terminal (pty) the same
way as it is started in a remote target (e.g. through kubectl exec or ssh):
a POSIX shell runs the start command in a terminal with TERM=xterm. No sshd or
other remote target is needed.

Python 3.13 and newer starts a new interactive REPL (_pyrepl) in a terminal.
It redraws every typed character with cursor control codes, which breaks the
setup of RawPythonShell, unless the shell does not use that REPL. The shells
must start with the same start command in all Python versions and without
PYTHON_BASIC_REPL, which is thus removed from the environment in the tests.
"""
import os
import sys
import pexpect
import pytest
from crl.interactivesessions.shells.rawpythonshell import RawPythonShell
from crl.interactivesessions.shells.msgpythonshell import MsgPythonShell


__copyright__ = 'Copyright (C) 2019-2025, Nokia'

PY_REPL_SETTINGS = ('PYTHON_BASIC_REPL', 'PYTHON_COLORS', 'PYTHONSTARTUP')


@pytest.fixture(autouse=True)
def python_in_terminal_env(monkeypatch):
    for name in PY_REPL_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('TERM', 'xterm')
    monkeypatch.setenv(
        'PATH',
        os.pathsep.join([os.path.dirname(sys.executable), os.environ['PATH']]))


@pytest.fixture
def start_in_terminal():
    terminals = []

    def start(shell):
        terminal = pexpect.spawn('/bin/sh', ['-c', shell.get_start_cmd()],
                                 timeout=10,
                                 dimensions=(400, 400),
                                 ignore_sighup=False)
        terminals.append(terminal)
        shell.set_terminal(terminal)
        shell.start()
        return terminal

    yield start

    for t in terminals:
        t.close(force=True)


def test_rawpythonshell_starts_in_terminal(start_in_terminal):
    shell = RawPythonShell()
    start_in_terminal(shell)
    shell.exit()


def test_msgpythonshell_starts_in_terminal(start_in_terminal):
    shell = MsgPythonShell()
    start_in_terminal(shell)
    try:
        assert not shell.exec_command('a = 1', timeout=5)
        assert shell.exec_command('a', timeout=5) == '1'
    finally:
        shell.exit()
