CONTIKI_PROJECT = root sensor malicious
all: $(CONTIKI_PROJECT)

CONTIKI = {{ contiki }}
TARGET ?= {{ target }}

# building blocks are written for RPL Classic (RPL Lite is Contiki-NG's default)
MAKE_ROUTING = MAKE_ROUTING_RPL_CLASSIC
MAKE_MAC = MAKE_MAC_CSMA

# only set for the malicious mote ; this enables the constants of its building blocks in project-conf.h
ifeq ($(MALICIOUS),1)
CFLAGS += -DMALICIOUS=1
endif

{% if energest %}# CPU and low-power time ("energest" parameter of the simulation)
PROJECT_SOURCEFILES += energest-log.c

{% endif %}include $(CONTIKI)/Makefile.include
