// This script works with and without Cooja's GUI ; variables are globals (no 'var') when used by the functions called
//  back by Cooja
FileWriter = Java.type("java.io.FileWriter");
FileOutputStream = Java.type("java.io.FileOutputStream");
DataOutputStream = Java.type("java.io.DataOutputStream");

powertracker = Java.from(sim.getCooja().getStartedPlugins()).filter(function(plugin) {
  return plugin.getClass().getSimpleName() == "PowerTracker";
})[0];

log.log("Opening log file writers...\n");
log_serial = new FileWriter("./data/serial.log");                // serial output of the motes
log_rpl = new FileWriter("./data/rpl.log");                      // RPL messages
log_relationships = new FileWriter("./data/relationships.log");  // changes of parent
log_power = new FileWriter("./data/powertracker.log");           // radio statistics

// Cooja's radio logger requires the GUI, hence the PCAP is written from here
pcap = new DataOutputStream(new FileOutputStream("./data/output.pcap"));
pcap.writeInt(0xa1b2c3d4 | 0);
pcap.writeShort(2);
pcap.writeShort(4);
pcap.writeInt(0);
pcap.writeInt(0);
pcap.writeInt(4096);
pcap.writeInt(195);  // LINKTYPE_IEEE802_15_4
medium = sim.getRadioMedium();
medium.getRadioTransmissionTriggers().addTrigger(pcap, function(event, obj) {
  if (event.toString() != "TRANSMISSION_FINISHED") { return; }
  var connection = medium.getLastConnection();
  if (connection == null) { return; }
  var packet = connection.getSource().getLastPacketTransmitted();
  if (packet == null) { return; }
  var data = packet.getPacketData(), start = connection.getStartTime();
  pcap.writeInt(Math.floor(start / 1000000));
  pcap.writeInt(start % 1000000);
  pcap.writeInt(data.length);
  pcap.writeInt(data.length);
  pcap.write(data, 0, data.length);
});

finish = function() {
  log_power.write(powertracker.radioStatistics(true, true, false));
  medium.getRadioTransmissionTriggers().deleteTriggers(pcap);
  log_serial.close();
  log_rpl.close();
  log_relationships.close();
  log_power.close();
  pcap.close();
  log.log("File writers closed\n");
};

TIMEOUT({{ timeout }}, finish(); log.testOK());
var next_sample = 0, period = {{ sampling_period }};

log.log("Starting script...\n");
while (true) {
  var line = time + "\tID:" + id + "\t" + msg + "\n";
  if (msg.startsWith("#L ")) {
    log_relationships.write(line);
  } else if (/^\[[A-Z]+ *: RPL /.test(msg)) {
    log_rpl.write(line);
  } else {
    log_serial.write(line);
  }
  if (time >= next_sample) {
    log_power.write(powertracker.radioStatistics(true, true, false));
    next_sample += period;
  }
  YIELD();
}
