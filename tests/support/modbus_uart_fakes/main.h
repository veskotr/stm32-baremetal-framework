#pragma once

#define HAL_UART_MODULE_ENABLED
#include <stdint.h>
typedef enum { HAL_OK, HAL_ERROR, HAL_BUSY, HAL_TIMEOUT } HAL_StatusTypeDef;
typedef struct { uint32_t CR1, CR3, DR; } USART_TypeDef;
typedef struct { uint32_t BaudRate, WordLength, StopBits, Mode, HwFlowCtl, OverSampling, Parity; } UART_InitTypeDef;
typedef struct { USART_TypeDef *Instance; UART_InitTypeDef Init; } UART_HandleTypeDef;
typedef struct { uint32_t unused; } GPIO_TypeDef;
#define UART_WORDLENGTH_8B 8U
#define UART_WORDLENGTH_9B 9U
#define UART_STOPBITS_1 1U
#define UART_STOPBITS_2 2U
#define UART_MODE_TX_RX 3U
#define UART_HWCONTROL_NONE 0U
#define UART_OVERSAMPLING_16 16U
#define UART_PARITY_NONE 0U
#define UART_PARITY_ODD 1U
#define UART_PARITY_EVEN 2U
#define UART_IT_RXNE 1U
#define UART_IT_TXE 2U
#define UART_FLAG_RXNE 1U
#define UART_FLAG_TXE 2U
#define __HAL_UART_ENABLE_IT(u, i) ((void)(u), (void)(i))
#define __HAL_UART_DISABLE_IT(u, i) ((void)(u), (void)(i))
#define __HAL_UART_GET_FLAG(u, i) ((void)(u), (void)(i), 0U)
#define __HAL_UART_GET_IT_SOURCE(u, i) ((void)(u), (void)(i), 0U)
#define USART_CR3_DEM (1U << 14)
#define USART_CR3_DEP (1U << 15)
#define UART_CR1_DEAT_ADDRESS_LSB_POS 21U
#define UART_CR1_DEDT_ADDRESS_LSB_POS 16U
#define USART_CR1_DEAT (31U << UART_CR1_DEAT_ADDRESS_LSB_POS)
#define USART_CR1_DEDT (31U << UART_CR1_DEDT_ADDRESS_LSB_POS)
HAL_StatusTypeDef HAL_UART_Abort(UART_HandleTypeDef *uart);
HAL_StatusTypeDef HAL_UART_DeInit(UART_HandleTypeDef *uart);
HAL_StatusTypeDef HAL_UART_Init(UART_HandleTypeDef *uart);
HAL_StatusTypeDef HAL_RS485Ex_Init(UART_HandleTypeDef *uart, uint32_t polarity, uint32_t assertion, uint32_t deassertion);
