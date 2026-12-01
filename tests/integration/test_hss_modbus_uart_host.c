#include "unity.h"
#include "hss_modbus_uart.h"
#include "hss_uart.h"
#include "main.h"
#include <string.h>
static USART_TypeDef registers;
UART_HandleTypeDef huart1 = { .Instance = &registers };
static unsigned normal_inits, rs485_inits;
static uint32_t polarity_seen, assertion_seen, deassertion_seen;
static HAL_StatusTypeDef init_result, deinit_result;
void setUp(void) {
    memset(&registers, 0, sizeof(registers));
    normal_inits = rs485_inits = 0;
    init_result = deinit_result = HAL_OK;
}
void tearDown(void) {}
HAL_StatusTypeDef HAL_UART_Abort(UART_HandleTypeDef *uart) { (void)uart; return HAL_OK; }
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef *uart) {
    uart->Instance->CR1 = uart->Instance->CR3 = 0;
    return deinit_result;
}
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *uart) { (void)uart; normal_inits++; return init_result; }
HAL_StatusTypeDef HAL_RS485Ex_Init(UART_HandleTypeDef *uart, uint32_t polarity, uint32_t assertion, uint32_t deassertion) {
    rs485_inits++; polarity_seen = polarity; assertion_seen = assertion; deassertion_seen = deassertion;
    uart->Instance->CR3 = USART_CR3_DEM | polarity;
    uart->Instance->CR1 = (assertion << UART_CR1_DEAT_ADDRESS_LSB_POS) | (deassertion << UART_CR1_DEDT_ADDRESS_LSB_POS);
    return init_result;
}
hss_result_t hss_uart_write(UART_HandleTypeDef *uart, const uint8_t *data, uint16_t length, uint32_t timeout_ms) {
    (void)uart; (void)data; (void)length; (void)timeout_ms; return HSS_OK;
}
hss_result_t hss_uart_read(UART_HandleTypeDef *uart, uint8_t *data, uint16_t length, uint32_t timeout_ms) {
    (void)uart; (void)data; (void)length; (void)timeout_ms; return HSS_OK;
}
static void configure_preserves_hardware_de(void) {
    registers.CR3 = USART_CR3_DEM | USART_CR3_DEP;
    registers.CR1 = (7U << UART_CR1_DEAT_ADDRESS_LSB_POS) | (11U << UART_CR1_DEDT_ADDRESS_LSB_POS);
    TEST_ASSERT_EQUAL(HSS_OK, hss_modbus_uart_configure(19200, 8, HSS_MODBUS_UART_PARITY_EVEN, HSS_MODBUS_UART_STOP_BITS_2));
#if HSS_BOARD_MODBUS_RS485_HARDWARE_DE
    TEST_ASSERT_EQUAL(1, rs485_inits);
    TEST_ASSERT_EQUAL(0, normal_inits);
    TEST_ASSERT_EQUAL(USART_CR3_DEP, polarity_seen);
    TEST_ASSERT_EQUAL(7, assertion_seen);
    TEST_ASSERT_EQUAL(11, deassertion_seen);
    TEST_ASSERT_EQUAL(USART_CR3_DEM | USART_CR3_DEP, registers.CR3);
#else
    TEST_ASSERT_EQUAL(0, rs485_inits);
    TEST_ASSERT_EQUAL(1, normal_inits);
#endif
    TEST_ASSERT_EQUAL(19200, huart1.Init.BaudRate);
    TEST_ASSERT_EQUAL(UART_PARITY_EVEN, huart1.Init.Parity);
    TEST_ASSERT_EQUAL(UART_STOPBITS_2, huart1.Init.StopBits);
}
static void configure_propagates_hal_failure(void) {
    init_result = HAL_TIMEOUT;
    TEST_ASSERT_EQUAL(HSS_TIMEOUT, hss_modbus_uart_configure(9600, 8, HSS_MODBUS_UART_PARITY_NONE, HSS_MODBUS_UART_STOP_BITS_1));
    deinit_result = HAL_ERROR;
    TEST_ASSERT_EQUAL(HSS_ERROR, hss_modbus_uart_configure(9600, 8, HSS_MODBUS_UART_PARITY_NONE, HSS_MODBUS_UART_STOP_BITS_1));
}
int main(void) {
    UNITY_BEGIN();
    RUN_TEST(configure_preserves_hardware_de);
    RUN_TEST(configure_propagates_hal_failure);
    return UNITY_END();
}
