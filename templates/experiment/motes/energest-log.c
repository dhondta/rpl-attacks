/*
 * This file is part of RPL Attacks Framework.
 *
 * It periodically prints the time spent by the mote in each state, measured by Energest, for the "energest" option of
 *  the simulations. It replaces the 'simple-energest' service of Contiki-NG, which does not fit in the ROM of the Sky
 *  motes and whose output takes a significant CPU time.
 *
 * The values are cumulative, in ticks of the rtimer (their 32 bits are enough for 36 hours).
 */

#include "contiki.h"
#include "sys/energest.h"
#include <stdio.h>

#define PERIOD (10 * CLOCK_SECOND)

#define TICKS(type) ((unsigned long)energest_type_time(ENERGEST_TYPE_##type))

PROCESS(energest_process, "Energest");
/*---------------------------------------------------------------------------*/
PROCESS_THREAD(energest_process, ev, data)
{
  static struct etimer timer;

  PROCESS_BEGIN();

  etimer_set(&timer, PERIOD);
  while(1) {
    PROCESS_WAIT_EVENT_UNTIL(etimer_expired(&timer));
    etimer_reset(&timer);
    energest_flush();
    printf("#E %lu %lu %lu %lu %lu/%u\n", TICKS(CPU), TICKS(LPM), TICKS(DEEP_LPM), TICKS(TRANSMIT), TICKS(LISTEN),
           (unsigned)ENERGEST_SECOND);
  }

  PROCESS_END();
}
/*---------------------------------------------------------------------------*/
/* called when Contiki-NG starts, thanks to BUILD_WITH_SIMPLE_ENERGEST */
void
simple_energest_init(void)
{
  process_start(&energest_process, NULL);
}
/*---------------------------------------------------------------------------*/
