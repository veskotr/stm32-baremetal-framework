import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('vscode_generate', ROOT / 'tools/vscode/generate.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DebugWorkflowTests(unittest.TestCase):
    def args(self):
        return argparse.Namespace(target='app', elf='/tmp/app.elf', openocd='openocd',
            gdb='gdb-multiarch', openocd_interface='interface/stlink.cfg',
            openocd_target='target/stm32g0x.cfg', openocd_transport='hla_swd',
            openocd_speed_khz=400, openocd_reset_config='srst_only srst_nogate connect_assert_srst')

    def test_cortex_transport_selected_between_interface_and_target(self):
        config = module.make_launch_config(self.args())
        self.assertEqual(config['configFiles'], ['target/stm32g0x.cfg'])
        self.assertEqual(config['openOCDPreConfigLaunchCommands'], [
            'source [find {interface/stlink.cfg}]', 'transport select hla_swd'])
        self.assertNotIn('serverArgs', config)
        self.assertEqual(config['openOCDLaunchCommands'], [
            'adapter speed 400', 'reset_config srst_only srst_nogate connect_assert_srst'])

    def test_default_reset_policy_does_not_override_target(self):
        args = self.args()
        args.openocd_reset_config = ''
        self.assertEqual(module.make_launch_config(args)['openOCDLaunchCommands'], ['adapter speed 400'])

    def test_regeneration_keeps_user_launch_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'launch.json'
            path.write_text(json.dumps({'configurations': [{'name': 'custom'}]}))
            module.update_launch(path, self.args())
            first = path.read_text()
            module.update_launch(path, self.args())
            self.assertEqual(first, path.read_text())
            self.assertEqual(json.loads(first)['configurations'][0], {'name': 'custom'})

    def test_cmake_flash_and_server_share_order_and_recovery_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base / 'main.c').write_text('int main(void) { return 0; }\n')
            (base / 'CMakeLists.txt').write_text(f'''cmake_minimum_required(VERSION 3.20)
project(debug_fixture C)
set(HSS_FRAMEWORK_ROOT "{ROOT}")
include("{ROOT}/cmake/hss_framework.cmake")
set(HSS_OPENOCD openocd)
add_library(board INTERFACE)
set_target_properties(board PROPERTIES HSS_OPENOCD_INTERFACE interface/stlink.cfg
 HSS_OPENOCD_TARGET target/stm32g0x.cfg HSS_OPENOCD_TRANSPORT hla_swd
 HSS_OPENOCD_SPEED_KHZ 400 HSS_OPENOCD_RESET_CONFIG "srst_only srst_nogate connect_assert_srst")
add_executable(app main.c)
set_target_properties(app PROPERTIES HSS_BOARD_TARGET board)
hss_add_flash_target(app)
hss_add_openocd_target(app)
''')
            subprocess.run(['cmake', '-S', str(base), '-B', str(base / 'build'), '-G', 'Ninja'], check=True, capture_output=True)
            for target in ('flash_app', 'openocd_app'):
                commands = subprocess.run(['ninja', '-C', str(base / 'build'), '-t', 'commands', target], check=True, capture_output=True, text=True).stdout
                line = next(line for line in commands.splitlines() if 'transport select' in line)
                ordered = ['interface/stlink.cfg', 'transport select hla_swd', 'target/stm32g0x.cfg', 'adapter speed 400', 'reset_config srst_only srst_nogate connect_assert_srst', '-c init']
                positions = [line.index(item) for item in ordered]
                self.assertEqual(positions, sorted(positions))
            # Explicit cache selection overrides the board's speed, and zero
            # must fail configuration instead of silently selecting a default.
            subprocess.run(['cmake', '-S', str(base), '-B', str(base / 'build'), '-DHSS_OPENOCD_SPEED_KHZ=700'], check=True, capture_output=True)
            commands = subprocess.run(['ninja', '-C', str(base / 'build'), '-t', 'commands', 'flash_app'], check=True, capture_output=True, text=True).stdout
            self.assertIn('adapter speed 700', commands)
            invalid = subprocess.run(['cmake', '-S', str(base), '-B', str(base / 'build'), '-DHSS_OPENOCD_SPEED_KHZ=0'], capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn('positive number of kHz', invalid.stderr)

if __name__ == '__main__':
    unittest.main()
