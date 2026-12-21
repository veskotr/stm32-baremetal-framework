#include "unity.h"

#include "hss_host_stm32_fakes.h"
#include "hss_uart.h"

struct __UART_HandleTypeDef
{
    unsigned unused;
};

static void uart_without_hal_reports_unsupported_without_driving_rs485(void)
{
    UART_HandleTypeDef uart = {0};
    GPIO_TypeDef de_port = {0};
    const hss_uart_rs485_config_t config = {
        .uart = &uart,
        .de_port = &de_port,
        .de_pin = GPIO_PIN_6,
        .de_active_high = false,
    };
    uint8_t byte = 0;

    hss_host_fakes_reset();
    TEST_ASSERT_EQUAL(HSS_INVALID_ARGUMENT, hss_uart_write(NULL, &byte, 1U, 1U));
    TEST_ASSERT_EQUAL(HSS_NOT_SUPPORTED, hss_uart_write(&uart, &byte, 1U, 1U));
    TEST_ASSERT_EQUAL(HSS_NOT_SUPPORTED, hss_uart_read(&uart, &byte, 1U, 1U));
    TEST_ASSERT_EQUAL(HSS_NOT_SUPPORTED, hss_uart_rs485_write(&config, &byte, 1U, 1U));
    TEST_ASSERT_EQUAL(GPIO_PIN_RESET, hss_fake_gpio_output_state(&de_port, GPIO_PIN_6));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(uart_without_hal_reports_unsupported_without_driving_rs485);
    return UNITY_END();
}
