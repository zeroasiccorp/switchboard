from siliconcompiler import Design

from switchboard import sb_path


class Common(Design):
    """switchboard.vh, the macros every switchboard bench includes.

    The UMI transactors that used to live here (uart_xactor, umi_gpio)
    are in the umi package (umi.sumi.UART, umi.sumi.GPIO), so
    switchboard depends on no umi code.
    """
    def __init__(self):

        super().__init__("common")

        self.set_dataroot('sb_verilog_common', sb_path() / "verilog" / "common")

        with self.active_fileset('rtl'):
            self.add_idir(".")
