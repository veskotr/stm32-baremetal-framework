# 0005 Preserve existing CubeMX startup

- Status: Accepted

## Context

Existing firmware can depend on startup sequencing and private peripheral
initializers in CubeMX's `Core/Src/main.c`. The STM32H563 controller sets up its
MPU before HAL initialization and runs an existing application from that entry
point.

## Decision

HSS board sync recognizes an existing `main()` definition in the CubeMX
entry-point file. It generates metadata while leaving CubeMX source files and
startup ownership with the application. HSS firmware targets can opt into
`BUILD_ONLY` to use the framework build and artifact generation alongside an
existing programming and debugging workflow.

## Consequences

Existing applications can adopt HSS tooling without migrating their startup.
An application that uses HSS board conveniences requiring startup hooks
supplies those integrations itself. The split-peripheral layout continues to
support application-owned `main()` and framework-generated init glue.
