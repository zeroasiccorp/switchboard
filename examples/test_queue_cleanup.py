from pathlib import Path
from unittest.mock import patch

import pytest

from switchboard import SbDut
from switchboard.autowrap import normalize_interfaces


@pytest.mark.parametrize("kind", ["sb", "umi", "axi", "axil", "apb"])
@pytest.mark.parametrize("absolute", [False, True], ids=["relative", "absolute"])
def test_cleanup_uses_registration_directory(kind, absolute, tmp_path, monkeypatch):
    """A later change of working directory must not redirect queue cleanup."""
    run = tmp_path / "run"
    run.mkdir()
    monkeypatch.chdir(run)
    direction = "input" if kind in ("sb", "umi") else "manager"
    interface = dict(type=kind, direction=direction)
    if absolute:
        interface["uri"] = str(run / "bus")
    dut = SbDut.__new__(SbDut)
    dut.intf_defs = normalize_interfaces({"bus": interface})
    uris = dut.get_uris()
    expected = [run / name for name in uris]
    assert expected

    with patch("switchboard._switchboard.delete_queues") as cleanup, \
            patch("atexit.register") as register:
        dut.remove_queues_on_exit()
        register.assert_called_once()
        cleanup.assert_not_called()
        monkeypatch.chdir(tmp_path)
        register.call_args.args[0]()
    cleanup.assert_called_once()
    assert [Path(name).absolute() for name in cleanup.call_args.args[0]] == expected
    assert dut.get_uris() == uris
