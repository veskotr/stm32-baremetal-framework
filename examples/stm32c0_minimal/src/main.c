#include "hss_platform.h"
#include "main.h"

int main(void)
{
    if (hss_platform_init() != HSS_OK) {
        Error_Handler();
    }

    while (1) {
    }
}
