CONTIKI = {{ contiki }}
COOJA = java -Xmx1024m --enable-native-access=ALL-UNNAMED -jar $(CONTIKI)/tools/cooja/build/libs/cooja.jar --contiki=$(CONTIKI)

.PHONY: run cooja

run:
	$(COOJA) --no-gui --no-log-color --logdir=. simulation.csc

cooja:
	$(COOJA) --gui simulation.csc
