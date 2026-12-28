#ifndef PROJECT_CONF_H_
#define PROJECT_CONF_H_

/* Print the "#L [parent] [0|1]" annotations when a mote changes its parent ;
   script.js collects these for drawing the DODAG */
#define LOG_CONF_WITH_ANNOTATE 1

/* Debug messages of RPL ("debug" parameter of the simulation) */
#if CONTIKI_TARGET_SKY
#define LOG_CONF_LEVEL_RPL LOG_LEVEL_NONE /* these do not fit in the 48kB of ROM */
#else
#define LOG_CONF_LEVEL_RPL {{ rpl_log_level }}
#endif

/* Motes only use UDP ; this saves ROM and RAM */
#define UIP_CONF_TCP 0

/* Room for one downward route per mote at the root (the default of the MSP430 platforms is 8) */
#define NETSTACK_MAX_ROUTE_ENTRIES {{ max_routes }}

/* A mote can only have routes through (this number - 3) direct children. The default of the z1 is 8, which is not enough
   when many motes are next to the root ; it is lower than 16 if the RAM is needed for the routes */
#if CONTIKI_TARGET_Z1
#define NBR_TABLE_CONF_MAX_NEIGHBORS {{ max_neighbors }}
#endif

{% if energest %}/* CPU and low-power time, printed by energest-log.c ("energest" parameter of the simulation) */
#define ENERGEST_CONF_ON 1
#define BUILD_WITH_SIMPLE_ENERGEST 1

{% endif %}#ifdef MALICIOUS
/* Constants set by the building blocks ; these also apply to the RPL library of the malicious mote */
{{ constants }}
#endif /* MALICIOUS */

#endif /* PROJECT_CONF_H_ */
