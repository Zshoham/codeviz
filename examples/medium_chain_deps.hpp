#include <iostream>
#include <string>

// --- Subsystem Components ---
struct PowerBus {
  PowerBus() { std::cout << "1. Power Bus Online\n"; }
};
struct Clock {
  Clock(PowerBus &p) { std::cout << "2. System Clock Synced\n"; }
};

struct Sensor {
  std::string name;
  Clock& clk;
  Sensor(Clock &c, std::string n) : clk(c), name(n) {
    std::cout << "3. Sensor " << name << " Active\n";
  }
};

struct NavigationArray {
  NavigationArray(Sensor &gps, Sensor &gyro, Sensor &accel) {
    std::cout << "4. Nav-Array Triangulated\n";
  }
};

struct CommLink {
  CommLink(PowerBus &p, Clock &c) { std::cout << "5. Comm Link Established\n"; }
};

struct AutopilotLogic {
  AutopilotLogic(NavigationArray &nav, CommLink &comm) {
    std::cout << "6. Autopilot Logic Loaded\n";
  }
};

// --- The Massive Controller Class ---

class FlightControlSystem {
public:
  FlightControlSystem(int serialNumber)
      : m_serial(serialNumber),
        // Initialization happens in the order of declaration below,
        // but we list them here for clarity.
        bus(), sysClock(bus), gps(sysClock, "GPS"), gyro(sysClock, "Gyro"),
        accel(sysClock, "Accel"), pitot(sysClock, "Pitot"),
        altimeter(sysClock, "Altimeter"), nav(gps, gyro, accel),
        comms(bus, sysClock), autopilot(nav, comms) {
    std::cout << "--- SYSTEM READY: SN " << m_serial << " ---\n";
  }

private:
  // DATA MEMBERS: These define the actual memory layout and init order.
  int m_serial;

  // Infrastructure
  PowerBus bus;
  Clock sysClock;

  // Sensors (Grouped)
  Sensor gps;
  Sensor gyro;
  Sensor accel;
  Sensor pitot;
  Sensor altimeter;
  // ... imagine 15 more sensors here ...

  // High-level Modules (Depending on the sensors/infra above)
  NavigationArray nav;
  CommLink comms;

  // Core Logic (Depending on everything above)
  AutopilotLogic autopilot;

  // Additional members for state tracking
  bool m_isLanded = true;
  double m_altitude = 0.0;
  double m_velocity = 0.0;
  // ... dozens of other primitive data members ...
};
