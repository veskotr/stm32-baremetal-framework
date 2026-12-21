# 0006 Integrate STM32C0 boards

- Status: Accepted

## Context

The STM32C011J6Mx is a Cortex-M0+ device in the STM32C0 family. It groups
GPIO interrupts into three vectors and uses separate HAL callbacks for
rising and falling edges. Current OpenOCD supports it through its STM32C0
target and direct SWD.

## Decision

Use the existing CubeMX board model for STM32C0. Derive CPU flags and the
device define from the startup file. Share the grouped EXTI mapping with
STM32G0 and use the existing edge callbacks. Generate direct SWD metadata
for the STM32C0 target. Keep STM32C0 startup integration in generated HSS
glue and preserve existing CubeMX interrupt handlers.

## Consequences

STM32C0 boards use the same sync and firmware targets as the other families.
Flash and debug require a debugger with STM32C0 support. The STM32C011J6Mx
board configuration owns the SO8N pin assignments and linker memory layout.

## Alternatives

A separate STM32C0 board integration would duplicate startup and EXTI
behavior already covered by the shared build and HAL.
