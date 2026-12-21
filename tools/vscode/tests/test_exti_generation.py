from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


class SharedExtiGenerationTests(unittest.TestCase):
    def test_stm32c0_exti_groups_match_device_vectors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'generate.cmake'
            script.write_text(f'''set(HSS_FRAMEWORK_ROOT "{ROOT}")
include("{ROOT}/cmake/hss_framework.cmake")
set(BOARD_MCU_FAMILY stm32c0)
set(BOARD_ROLE_EXTI_FIRST PA0)
set(BOARD_ROLE_EXTI_SECOND PA3)
set(BOARD_ROLE_EXTI_THIRD PA8)
set(BOARD_ROLE_EXTI_FOURTH PA13)
hss_write_board_roles_header(fixture INCLUDE_DIR IRQ_SOURCE)
''')
            subprocess.run(['cmake', '-P', str(script)], cwd=root, check=True, capture_output=True)
            header = (root / 'hss_generated/fixture/hss_board_roles.h').read_text()
            generated = (root / 'hss_generated/fixture/hss_board_irqs.c').read_text()
            for group in ('0_1', '2_3', '4_15'):
                self.assertIn(f'EXTI{group}_IRQn', header)
                self.assertEqual(generated.count(f'void EXTI{group}_IRQHandler(void)'), 1)
            for pin in (0, 3, 8, 13):
                self.assertIn(f'HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_{pin});', generated)

    def test_cubemx_handler_is_not_duplicated_when_it_uses_pin_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'interrupts.c'
            source.write_text('''/* void EXTI0_1_IRQHandler(void) { example only } */
void EXTI4_15_IRQHandler(void)
{
 HAL_GPIO_EXTI_IRQHandler(MAX31865_DRDY_1_Pin);
 HAL_GPIO_EXTI_IRQHandler(MAX31865_DRDY_2_Pin);
}
''')
            script = root / 'generate.cmake'
            script.write_text(f'''set(HSS_FRAMEWORK_ROOT "{ROOT}")
include("{ROOT}/cmake/hss_framework.cmake")
set(BOARD_MCU_FAMILY stm32g0)
set(BOARD_CORE_SOURCES "{source}")
set(BOARD_ROLE_EXTI_FIRST PB5)
set(BOARD_ROLE_EXTI_SECOND PB6)
set(BOARD_ROLE_EXTI_OTHER PA0)
hss_write_board_roles_header(fixture INCLUDE_DIR IRQ_SOURCE)
''')
            subprocess.run(['cmake', '-P', str(script)], cwd=root, check=True, capture_output=True)
            generated = (root / 'hss_generated/fixture/hss_board_irqs.c').read_text()
            self.assertNotIn('void EXTI4_15_IRQHandler', generated)
            self.assertIn('void EXTI0_1_IRQHandler', generated)

    def test_pin_zero_is_valid_for_gpio_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'generate.cmake'
            script.write_text(f'''set(HSS_FRAMEWORK_ROOT "{ROOT}")
include("{ROOT}/cmake/hss_framework.cmake")
set(BOARD_MCU_FAMILY stm32g0)
set(BOARD_ROLE_SENSOR_SPI SPI1)
set(BOARD_ROLE_SENSOR_CS PB0)
set(BOARD_ROLE_STATUS_LED PA0)
set(BOARD_ROLE_MODBUS_UART USART1)
set(BOARD_ROLE_MODBUS_RS485_DE PC0)
set(BOARD_ROLE_EXTI_TEST PD0)
hss_write_board_roles_header(fixture INCLUDE_DIR IRQ_SOURCE)
''')
            subprocess.run(['cmake', '-P', str(script)], cwd=root, check=True, capture_output=True)
            header = (root / 'hss_generated/fixture/hss_board_roles.h').read_text()
            for role in ('SENSOR_CS', 'STATUS_LED', 'MODBUS_RS485_DE', 'EXTI_TEST'):
                self.assertIn(f'#define HSS_BOARD_{role}_PIN GPIO_PIN_0', header)

    def test_five_inputs_share_one_handler_and_dispatch_every_pending_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'generate.cmake'
            script.write_text(f'''set(HSS_FRAMEWORK_ROOT "{ROOT}")
include("{ROOT}/cmake/hss_framework.cmake")
set(BOARD_MCU_FAMILY stm32g0)
foreach(CH RANGE 1 5)
 math(EXPR PIN "4 + ${{CH}}")
 set(BOARD_ROLE_EXTI_DRDY_${{CH}} PB${{PIN}})
endforeach()
hss_write_board_roles_header(fixture INCLUDE_DIR IRQ_SOURCE)
file(WRITE "${{CMAKE_BINARY_DIR}}/irq_path.txt" "${{IRQ_SOURCE}}")
''')
            subprocess.run(['cmake', '-P', str(script)], cwd=root, check=True, capture_output=True)
            irq = Path((root / 'irq_path.txt').read_text())
            first = irq.read_text()
            self.assertEqual(first.count('void EXTI4_15_IRQHandler(void)'), 1)
            fake = root / 'fake.c'
            fake.write_text('''#include <stdint.h>
#include <assert.h>
static unsigned pending, called;
void HAL_GPIO_EXTI_IRQHandler(unsigned pin) { if (pending & pin) { called |= pin; pending &= ~pin; } }
''' + first.replace('#include "hss_board_roles.h"', '') + '''
int main(void) {
 pending = (1U << 5) | (1U << 7) | (1U << 9);
 EXTI4_15_IRQHandler();
 assert(pending == 0);
 assert(called == ((1U << 5) | (1U << 7) | (1U << 9)));
 return 0;
}
''')
            # The actual generated ISR is compiled and exercised with simultaneous
            # pending inputs; the HAL fake models pending-bit gated dispatch.
            pin_defines = [f'-DGPIO_PIN_{pin}={1 << pin}' for pin in range(5, 10)]
            binary = root / 'irq_test'
            subprocess.run(['cc', '-std=c11', *pin_defines, str(fake), '-o', str(binary)], check=True, capture_output=True)
            subprocess.run([str(binary)], check=True)
            subprocess.run(['cmake', '-P', str(script)], cwd=root, check=True, capture_output=True)
            self.assertEqual(irq.read_text(), first)

if __name__ == '__main__':
    unittest.main()
