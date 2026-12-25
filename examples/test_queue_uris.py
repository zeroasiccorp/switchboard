# Copyright (c) 2026 Zero ASIC Corporation
# This code is licensed under Apache License 2.0 (see LICENSE for details)

import numpy as np
import pytest

from switchboard import PySbRx, PySbTx, UmiTxRx, PySbPacket


@pytest.mark.parametrize('queue_type', [PySbTx, PySbRx])
def test_sb_queue_uri(tmp_path, queue_type):
    first = str(tmp_path / 'first.q')
    second = str(tmp_path / 'second.q')
    queue = queue_type()
    assert queue.uri == ''
    queue.init(first)
    assert queue.uri == first
    queue.init()
    assert queue.uri == first
    queue.init(second)
    assert queue.uri == second
    with pytest.raises(AttributeError):
        queue.uri = first


def test_umi_queue_uris(tmp_path):
    tx = str(tmp_path / 'tx.q')
    rx = str(tmp_path / 'rx.q')
    second_tx = str(tmp_path / 'next_tx.q')
    second_rx = str(tmp_path / 'next_rx.q')
    umi = UmiTxRx()
    assert umi.tx_uri == ''
    assert umi.rx_uri == ''
    umi.init_queues(tx_uri=tx)
    assert umi.tx_uri == tx
    assert umi.rx_uri == ''
    umi.init_queues(rx_uri=rx)
    assert umi.tx_uri == tx
    assert umi.rx_uri == rx
    umi.init_queues(tx_uri=second_tx)
    assert umi.tx_uri == second_tx
    assert umi.rx_uri == rx
    # The wrapped PyUmi object can also be initialized directly.
    umi.umi.init(rx_uri=second_rx)
    assert umi.tx_uri == second_tx
    assert umi.rx_uri == second_rx
    with pytest.raises(AttributeError):
        umi.tx_uri = tx
    with pytest.raises(AttributeError):
        umi.rx_uri = rx


def test_queue_uri_matches_connection(tmp_path):
    uri = str(tmp_path / 'loopback.q')
    tx = PySbTx(uri)
    rx = PySbRx(tx.uri)
    assert rx.uri == uri
    data = np.arange(52, dtype=np.uint8)
    assert tx.send(PySbPacket(destination=123, flags=1, data=data), blocking=False)
    packet = rx.recv(blocking=False)
    assert packet.destination == 123
    assert packet.flags == 1
    np.testing.assert_array_equal(packet.data, data)
