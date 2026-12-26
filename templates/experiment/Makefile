CONTIKI = {{ contiki }}
COOJA = java -Xmx1024m --enable-native-access=ALL-UNNAMED -jar $(CONTIKI)/tools/cooja/build/libs/cooja.jar --contiki=$(CONTIKI)
TASK ?= run

.PHONY: run cooja

# the PID is saved so that the framework can kill a pending task
run:
	$(COOJA) --no-gui --no-log-color --logdir=. simulation.csc & echo $$! > .$(TASK); wait $$!

cooja:
	$(COOJA) --gui simulation.csc & echo $$! > .$(TASK); wait $$!; rm -f .$(TASK)
