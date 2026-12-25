#!/usr/bin/env python

# Copyright (c) 2026 Zero ASIC Corporation
# This code is licensed under Apache License 2.0 (see LICENSE for details)

import pytest

from switchboard.autowrap import autowrap


def wrap(tmp_path, interfaces, resets, tieoffs=None):
    filename = autowrap(
        instances={'dut': 'dut'},
        parameters={'dut': {}},
        interfaces={'dut': interfaces},
        clocks={'dut': ['clk']},
        resets={'dut': resets},
        tieoffs={'dut': tieoffs or {}},
        filename=tmp_path / 'testbench.sv'
    )

    return filename.read_text()


# the transactors have to be held in reset for as long as any part of the design
# is in reset.  otherwise transactions are driven into a DUT that hasn't come out
# of reset yet, which hangs the simulation if the DUT holds its "ready" signals
# high during reset.  see https://github.com/zeroasiccorp/switchboard/issues/275

@pytest.mark.parametrize('name,intf,macro', [
    ('sb_in', dict(type='sb', dw=32, direction='input'), 'QUEUE_TO_SB_SIM'),
    ('sb_out', dict(type='sb', dw=32, direction='output'), 'SB_TO_QUEUE_SIM'),
    ('umi_in', dict(type='umi', dw=32, cw=32, aw=64, direction='input'), 'QUEUE_TO_UMI_SIM'),
    ('umi_out', dict(type='umi', dw=32, cw=32, aw=64, direction='output'), 'UMI_TO_QUEUE_SIM'),
    ('s_axi', dict(type='axi', dw=32, aw=16, idw=8, direction='subordinate'), 'SB_AXI_M'),
    ('s_axil', dict(type='axil', dw=32, aw=16, direction='subordinate'), 'SB_AXIL_M'),
])
def test_transactor_held_in_reset(tmp_path, name, intf, macro):
    text = wrap(tmp_path, {name: intf}, [dict(name='rst', delay=8)])

    line = next(line for line in text.splitlines() if macro in line)

    # the transactor reset is the last bit of the reset vector to be de-asserted,
    # making it the logical OR of every reset driven into the design
    assert line.rstrip().endswith('rstvec[8]);'), line

    # the reset vector has to be declared before the transactors that use it
    assert text.index('rstvec = ') < text.index(macro)


def test_transactor_reset_tied_off_without_resets(tmp_path):
    text = wrap(tmp_path, {'s_axil': dict(type='axil', dw=32, aw=16,
        direction='subordinate')}, [])

    assert 'rstvec' not in text

    line = next(line for line in text.splitlines() if 'SB_AXIL_M' in line)
    assert line.rstrip().endswith("1'b0);"), line


@pytest.mark.parametrize('value,width,fmt,expected', [
    (42, 8, None, "8'd42"),
    (0xcafe, 16, 'hex', "16'hcafe"),
    (5, 3, 'bin', "3'b101"),
    (63, 6, 'oct', "6'o77"),
    (-3, 8, 'dec', "-8'd3"),
    (-3, 8, 'hex', "-8'h3"),
    (0, 1, None, "1'd0"),
    (1 << 63, 64, 'hex', "64'h8000000000000000"),
])
def test_integer_tieoff(tmp_path, value, width, fmt, expected):
    tieoff = dict(value=value, width=width)
    if fmt is not None:
        tieoff['format'] = fmt
    original = tieoff.copy()
    text = wrap(tmp_path, {}, [], {'signal': tieoff})
    assert f'wire [{width - 1}:0] dut_tieoff_signal;' in text
    assert f'assign dut_tieoff_signal = {expected};' in text
    assert '.signal(dut_tieoff_signal)' in text
    assert tieoff == original


def test_tieoff_existing_forms(tmp_path):
    text = wrap(tmp_path, {}, [], {
        'integer': 1,
        'expression': dict(value="{4'hc, 4'h3}", width=8),
        'disconnected': None,
        'custom': dict(value=42, width=8, wire='custom_wire'),
    })
    assert "assign dut_tieoff_integer = 1'd1;" in text
    assert "assign dut_tieoff_expression = {4'hc, 4'h3};" in text
    assert '.disconnected()' in text
    assert 'dut_tieoff_disconnected' not in text
    assert "assign custom_wire = 8'd42;" in text
    assert '.custom(custom_wire)' in text


def test_invalid_integer_tieoff_format(tmp_path):
    with pytest.raises(ValueError, match='Unsupported integer tieoff format'):
        wrap(tmp_path, {}, [], {'signal': dict(value=42, width=8, format='float')})
