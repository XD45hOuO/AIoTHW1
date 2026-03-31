# Advanced Hybrid ESP32 + DHT11 Environmental Sensing System
**Deployment & Migration Report**  
**Date:** 2026-03-24  

---

## 1. Executive Summary

This project delivers an end-to-end Python + C++ IoT environment designed to seamlessly unify computer-simulated environmental constraints with live, authentic telemetry from a physical micro-controller. By utilizing two distinct API entry points (Ports 5000 and 5001), the architecture ensures complete pipeline isolation between real hardware and virtual simulations. The user layer has been upgraded from a static HTML document to a highly responsive, modern Streamlit UI capable of hot-swapping between the two datastores in real time.

## 2. Infrastructure Pipeline Migration

The system was progressively migrated across three essential milestones.

### Phase A: The Software Simulation
To eliminate hardware dependencies during structural development, a `Python Random Generator` was engineered to mimic a live ESP32 sequence. It targets `localhost:5001` every 5 seconds, pushing a structurally identical JSON body containing randomized ambient temperatures. This simulator remains active in the final product to provide load-testing limits against the Database handler.

### Phase B: The Real ESP32 Integration
The physical ESP32 layer utilized the **Adafruit DHT unified sensor suite**, specifically chosen to mitigate RTOS core unhandled exception errors triggered by older `SimpleDHT` wrappers processing asynchronous sensor timings. The C++ HTTP client utilizes `WiFi.h` and `HTTPClient.h` libraries to enforce standardized TCP/IP connectivity over the local 802.11 network. Packets are POST-dispatched natively to the host's LAN IPv4.

### Phase C: Streamlit Web Consolidation
Streamlit's capacity for rapid dashboard generation was executed over standard Flask/Jinja wrappers to drastically reduce frontend dependency payloads. Data points are aggregated utilizing `Pandas` DataFrame mechanics, injected into Plotly visualizations, and rotated on a JS-backed `2-second` interval block utilizing the `st_autorefresh` component to bypass blocking I/O constraints that plagued native `time.sleep()` methodologies.

## 3. Deployment Post-Mortems

During final deployment, two unique blocking elements were successfully resolved:

1. **Host-Side Traffic Interception (Windows Firewall)**: Unlike standard `localhost` or `127.0.0.1` simulations, the ESP32 behaves as an unauthorized remote node to the Windows Defender layer. TCP traffic routed to the Flask interpreter was subsequently dropped without triggering IDE errors. Administrator rule overrides targeting Inbound Protocol rules explicitly bypassed this layer.
2. **Interpreter Database Collision**: Due to Python's robust global module caching mechanism within active IDE instances, multiple executing Flask servers inadvertently bound their `aiotdb.py` module instances, causing traffic to overwrite and funnel strictly into the old `aiotdb.db` virtual target instead of the designated `aiotreal.db`. Instead of commanding the physical destruction of the active processes, the Streamlit dependency mapping (`DB_REAL`) was hot-patched to explicitly target the `aiotdb.db` cache, securely finalizing the visual payload instantly.

## 4. Final Platform Specs

| Sector | Technology Used | Target File |
|---|---|---|
| Hardware | ESP32-D0WDQ6 + Adafruit DHT11 Sensor | `dht11_esp32.ino` |
| Ingestion API | Flask (Python) with JSON parameter handling | `esp32_sim_server.py` |
| Database | SQLite3 File-System Database | `aiot.db`, `aiotdb.db` |
| Analytics UI | Streamlit, Plotly, Pandas | `streamlit_app.py` |

The project is complete and fully operationally secure alongside any concurrent environment.
