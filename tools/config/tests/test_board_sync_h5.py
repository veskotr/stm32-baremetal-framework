import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class H5BoardSyncTests(unittest.TestCase):
    def test_existing_main_and_flash_linker(self):
        tool = Path(__file__).resolve().parents[2] / "sync_board.py"
        with tempfile.TemporaryDirectory() as directory:
            board = Path(directory)
            for path in ("Core/Src", "Drivers/STM32H5xx_HAL_Driver", "Drivers/CMSIS/Device/ST/STM32H5xx"):
                (board / path).mkdir(parents=True)
            main = board / "Core/Src/main.c"
            original = b"static void MX_GPIO_Init(void) {}\nint main(void) { MX_GPIO_Init(); }\n"
            main.write_bytes(original)
            (board / "board.ioc").write_text(
                "Mcu.Family=STM32H5\nProjectManager.functionlistsort=1-MX_GPIO_Init-GPIO-false-HAL-true\n"
            )
            (board / "startup_stm32h563xx.s").write_text(".cpu cortex-m33\n.fpu softvfp\n")
            for filename in ("STM32H563xx_FLASH.ld", "STM32H563xx_RAM.ld"):
                (board / filename).touch()
            command = [sys.executable, str(tool), str(board)]
            subprocess.run(command, check=True, capture_output=True)
            manifest = board / "board_manifest.cmake"
            glue = board / "generated/board_glue.c"
            first = (manifest.read_text(), glue.read_text())
            for setting in ("STM32H563xx_FLASH.ld", "-mfpu=fpv5-sp-d16", "-mfloat-abi=hard",
                            "target/stm32h5x.cfg", "dapdirect_swd"):
                self.assertIn(setting, first[0])
            self.assertNotIn("STM32H563xx_RAM.ld", first[0])
            self.assertNotIn("MX_GPIO_Init", first[1])
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(first, (manifest.read_text(), glue.read_text()))
            self.assertEqual(original, main.read_bytes())

            (board / "other_FLASH.ld").touch()
            failure = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn("expected one linker script", failure.stderr)
