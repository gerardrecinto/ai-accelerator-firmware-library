// SPDX-License-Identifier: Apache-2.0
// Module 02 demo: decode the simulated accelerator STATUS register with the real macros.
#include <stdio.h>
#include "accel/regs.h"

static void decode(uint32_t st)
{
    printf("STATUS=0x%08x  ready=%u busy=%u done=%u error=%u in_reset=%u err_code=0x%02x\n", st,
           !!(st & ST_READY), !!(st & ST_BUSY), !!(st & ST_DONE), !!(st & ST_ERROR),
           !!(st & ST_IN_RESET), ST_ERR_CODE(st));
}

int main(void)
{
    decode(ST_READY);
    decode(ST_BUSY);
    uint32_t st = ST_ERROR;
    st = FIELD_SET(st, ST_ERR_SHIFT, ST_ERR_MASK, ERR_DMA);
    decode(st);
    uint32_t ctrl = 0;
    ctrl |= CTRL_ENABLE | CTRL_IRQ_EN; /* set bits */
    ctrl &= ~CTRL_IRQ_EN;              /* clear a bit */
    ctrl ^= CTRL_START;                /* toggle */
    printf("CTRL=0x%x\n", ctrl);
    return 0;
}
