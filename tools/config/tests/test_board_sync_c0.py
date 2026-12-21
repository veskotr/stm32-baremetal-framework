import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class C0BoardSyncTests(unittest.TestCase):
    def test_stm32c011j6_manifest(self):
        tool = Path(__file__).resolve().parents[2] / "sync_board.py"
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory)
            for path in ("Core/Inc", "Core/Src", "Drivers/STM32C0xx_HAL_Driver", "Drivers/CMSIS/Device/ST/STM32C0xx"):
                (board / path).mkdir(parents=True)
            (board / "board.ioc").write_text(
                "Mcu.Family=STM32C0\nMcu.UserName=STM32C011J6Mx\n"
                "ProjectManager.functionlistsort=1-MX_GPIO_Init-GPIO-false-HAL-true,"
                "0-MX_CORTEX_M0+_Init-CORTEX_M0+-false-HAL-true\n"
            )
            header = board / "Core/Inc/main.h"
            header.write_text("void Error_Handler(void);\n")
            (board / "Core/Inc/gpio.h").write_text("void MX_GPIO_Init(void);\n")
            (board / "startup_stm32c011xx.s").write_text(".cpu cortex-m0plus\n")
            (board / "STM32C011J6MX_FLASH.ld").touch()
            command = [sys.executable, str(tool), str(board)]
            subprocess.run(command, check=True, capture_output=True)

            manifest = board / "board_manifest.cmake"
            original = manifest.read_bytes()
            glue = (board / "generated/board_glue.c").read_text()
            self.assertIn("MX_GPIO_Init();", glue)
            self.assertNotIn("MX_CORTEX_M0+_Init", glue)
            self.assertEqual(header.read_text(), "void Error_Handler(void);\n")
            for setting in (
                "set(BOARD_MCU_FAMILY stm32c0)",
                "set(BOARD_MCU_DEVICE STM32C011J6Mx)",
                "set(BOARD_MCU_DEFINE STM32C011xx)",
                "-mcpu=cortex-m0plus",
                "-mfloat-abi=soft",
                "set(BOARD_OPENOCD_INTERFACE interface/stlink.cfg)",
                "set(BOARD_OPENOCD_TARGET target/stm32c0x.cfg)",
                "set(BOARD_OPENOCD_TRANSPORT swd)",
            ):
                self.assertIn(setting, original.decode())

            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(original, manifest.read_bytes())
