# CubeMX Workflow

CubeMX remains the source of truth for board configuration.

CubeMX owns:
- `.ioc`
- `Core/`
- `Drivers/`
- startup files
- linker scripts
- HAL configuration
- interrupt and MSP code

The framework owns:
- board metadata derived from CubeMX output
- semantic role mappings that CubeMX cannot know
- CMake build integration
- build, flash, debug, and report targets

## Expected CubeMX Settings

Use these settings for board projects that will be consumed by the framework:

- Toolchain: `Makefile`
- Generate under root: disabled
- Application Structure: `Advanced` when offered, so sources and headers go into `Core/Src` and `Core/Inc`
- Generate peripheral initialization as separate `.c/.h` files: enabled
- Keep user code: enabled
- Do not generate `main()`: enabled
- Copy required library files into the project or otherwise make `Drivers/` available in the board directory

Application repositories should keep board directories outside the framework tree and point CMake at them with `HSS_BOARD_PATHS`. The temporary reference boards for framework examples live under `examples/boards/`.

## Sync Flow

Existing applications can retain a CubeMX `main()` in `Core/Src/main.c`.
Sync preserves that startup path and leaves the CubeMX C and header files
untouched in this layout. Use explicit HAL helpers after normal startup.
Board conveniences that rely on HSS startup hooks need application integration.

HSS selects the unique `*_FLASH.ld` when CubeMX emits flash and RAM linker
scripts. STM32H5 Cortex-M33 builds use FPv5 single-precision hard-float flags.
STM32H5 debug metadata uses ST-LINK direct SWD and requires OpenOCD with
`target/stm32h5x.cfg`.

For the STM32C011J6Mx, select the SO8N part in CubeMX and enable
**Serial Wire** under **System Core → DEBUG** if you use ST-LINK.
PA13/SWDIO and PA14/SWCLK occupy package
pins 7 and 8, respectively. See the [STM32C011 datasheet](https://www.st.com/resource/en/datasheet/stm32c011j6.pdf).

HSS derives the Cortex-M0+ soft-float flags and
the `STM32C011xx` device define from the CubeMX startup file. The linker
script supplies the device's 32 KiB of flash and 6 KiB of SRAM.
For an application-owned `main()`, call `hss_platform_init()` to run the
generated clock and peripheral init glue. STM32C0 projects that need
application-specific interrupt hooks must supply those integrations.

The STM32C0 flash and debug targets require an OpenOCD build with
`target/stm32c0x.cfg` and an `interface/stlink.cfg` that supports direct
`swd`. If your OpenOCD lacks this support, you can program the generated
HEX with STM32CubeProgrammer over SWD. See the upstream
[target script](https://github.com/openocd-org/openocd/blob/master/tcl/target/stm32c0x.cfg)
and [ST-LINK interface](https://github.com/openocd-org/openocd/blob/master/tcl/interface/stlink.cfg).

After creating or regenerating a CubeMX project, run the CMake sync target:

```sh
cmake --build build/debug --target hss_sync_boards
```

If the project has not been configured yet and the board does not have generated metadata, configure with `HSS_BOARD_AUTO_SYNC=ON` or run the underlying sync script once:

```sh
python3 third_party/stm32-baremetal-framework/tools/sync_board.py boards/<board>
```

The wrapper above calls the `tools/board_sync/` package. New automation should follow the same shape: a small command entrypoint with reusable logic in a focused package.

The sync script reads the `.ioc` and generated folder layout, then writes:

- `board_manifest.cmake`: generated framework metadata
- `generated/board_config.h`: generated framework capability defines
- `generated/board_glue.c`: generated compatibility glue such as `clock_init()`, `board_clock_config()`, and `board_init()`
- `board_roles.cmake`: editable semantic role mapping, created only if missing

Regeneration flow:

1. Regenerate the project in CubeMX.
2. Build normally; `HSS_BOARD_SYNC_BEFORE_BUILD=ON` runs board sync before compiling the selected board.
3. If CubeMX added or removed source files, reconfigure CMake so the build graph reloads `board_manifest.cmake`.
4. Review changes to generated metadata.
5. Keep semantic roles in `board_roles.cmake`.

The sync script must not edit CubeMX-generated source files. Framework hooks should be generated into the board `generated/` directory or live in framework-owned files outside CubeMX output.

## Automatic Sync

When CMake selects a board and `board_manifest.cmake` is missing, `HSS_BOARD_AUTO_SYNC=ON` lets configure run the sync tool automatically. Disable it with `-DHSS_BOARD_AUTO_SYNC=OFF` if you prefer a hard failure and a manual sync command.

When `HSS_BOARD_SYNC_BEFORE_BUILD=ON`, the selected board's `sync_board_<board>` target runs before board compilation. `hss_sync_boards` is the stable aggregate target users can run manually without knowing the selected board's generated target suffix. Generated files are only rewritten when content changes, so a normal no-change build should not rebuild just because sync ran.

## Current Reference Boards

Current synced boards:

- `examples/boards/blue_pill_temp_transmitter`
- `examples/boards/stm32g071kb_temp_transmitter`
- `examples/boards/stm32c011j6_minimal`

After regenerating a board in CubeMX, rerun the sync command for that board and rebuild the matching example.

The Python test lane copies the reference boards to temporary directories,
runs sync twice for each, and verifies that the generator-owned manifest,
capability header, and glue source are byte-identical after the second run.

### GPIO zero and grouped EXTI inputs

Pin zero is valid in GPIO roles (for example sensor CS `PB0`). STM32C0 and STM32G0 GPIO
interrupts use the HAL rising/falling callback hooks; the framework bridges both
to the same registered GPIO callback table used by the STM32F1 callback hook.
Named inputs on PB5 through PB9 share `EXTI4_15_IRQHandler`; generated glue visits
each configured pin, allowing the HAL to dispatch all simultaneously pending
lines. CubeMX still owns the pin's edge/EXTI routing configuration.

When CubeMX already defines a role's IRQ handler in its C sources, HSS keeps
that definition and does not generate a competing shim. This detection uses the
function definition, so CubeMX pin labels such as `MAX31865_DRDY_1_Pin` are valid.
Ensure CubeMX's grouped handler services every pin configured in that IRQ group.
