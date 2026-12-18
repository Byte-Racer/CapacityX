# CapacityX: An ESP32-Based Capacity Tester for Lithium-Ion Cells

Semester IV Mini Project, Department of Electrical Engineering  
Sardar Patel College of Engineering, Mumbai (Academic Year 2025-26)

## Abstract

CapacityX is a bench instrument for estimating the usable capacity of a single cylindrical lithium-ion cell. The cell is discharged through an op-amp controlled MOSFET stage to a fixed cutoff voltage while an INA219 monitor samples the current. An ESP32 integrates the samples to obtain the delivered charge (mAh) and energy (Wh), supervises cell voltage and temperature, and reports the readings on an OLED display, the Blynk IoT platform and a browser dashboard. A TP4056 module provides charging, so that a cell can be charged and discharged on the same instrument. This repository contains the circuit schematic, enclosure models, dashboard source and photographs of the prototype, together with a description of the measurement method and firmware design.

![Prototype assembled on zero PCB](docs/images/assembly_zeropcb.jpg)

*Figure 1. Prototype assembled on zero PCB with a Molicel INR-21700-P42A cell installed. The display shows the mode selection menu.*

## 1. Introduction

Lithium-ion cells lose capacity with use and storage as side reactions consume lithium and active material and raise the internal resistance [1]. The loss cannot be read from the label or from a single open-circuit voltage measurement, which is a practical difficulty in student laboratories where cells are often salvaged from old packs or shared between projects. A circuit designed around the nominal capacity of such a cell may run for a fraction of the expected time.

Commercial analysers address this problem, but they are not commonly stocked in undergraduate laboratories and their operation is closed to the user. The present work was undertaken to build a low-cost tester in which each stage of the measurement is accessible for study. The objectives were to:

1. discharge a single cell at a controlled current to a cutoff voltage of 2.80 V;
2. measure the discharge current on the high side of the cell and integrate it to obtain capacity and energy;
3. monitor cell temperature and interrupt the test at 40 °C;
4. present the readings locally and over Wi-Fi; and
5. include a charging stage so that a complete cycle can be carried out in one session.

The instrument is intended for teaching and for comparative assessment of cells. It is not a substitute for a calibrated battery analyser.

## 2. Hardware Design

### 2.1 Circuit overview

The schematic was prepared in EasyEDA and is divided into functional blocks for power input, voltage regulation, charging, discharge control, current sensing, temperature sensing, switching, user input and display.

![Circuit schematic](hardware/schematic/capacityx_schematic.png)

*Figure 2. Circuit schematic. Vector versions are available in [PDF](hardware/schematic/capacityx_schematic.pdf) and [SVG](hardware/schematic/capacityx_schematic.svg) form.*

| Component | Role |
|---|---|
| ESP32 development board [2] | Control, data acquisition, PWM generation and Wi-Fi |
| INA219 module [3] | High-side current and bus voltage measurement over I2C |
| LM358 operational amplifier [4] | Discharge current control |
| IRL540NS N-channel MOSFET [5] | Discharge pass element |
| R1, 3 Ω, 1 W | Source resistor for current feedback |
| LM35 [6] | Cell temperature measurement |
| TP4056 module [7] | Single-cell lithium-ion charging |
| Single-channel relay module | Switching of the cell between charge and discharge paths |
| AMS1117-3.3 | 3.3 V supply for logic and sensors |
| 1.3 inch OLED, SH1106, 128 x 64 | Local display |
| Three push buttons | Menu navigation (up, down, select) |

Power is taken from a 5 V USB Type-C input. The 5 V rail supplies the charger, relay and operational amplifier, and the AMS1117 derives the 3.3 V rail.

### 2.2 Discharge stage

The discharge current is set by a closed-loop current sink. A PWM output of the ESP32 is attenuated by R2 (10 kΩ) and R3 (1 kΩ) and smoothed by C2 (100 nF). The resulting DC level is applied to the non-inverting input of the LM358, which drives the MOSFET gate. The voltage across R1 is returned to the inverting input, so the loop settles when the drop across R1 equals the reference. For a PWM duty ratio *D* and a logic supply of 3.3 V, the discharge current is

```math
I_{dis} = \frac{3.3\,D}{R_1}\cdot\frac{R_3}{R_2 + R_3}
```

The current is therefore determined by the duty ratio and the resistor values, and is to first order independent of the cell voltage as the cell discharges.

### 2.3 Sensing

The INA219 is placed in the positive lead of the cell. High-side placement keeps the cell negative terminal at circuit ground and leaves the reading unaffected by voltage drops in the ground return. Cell voltage is measured separately through a 200 kΩ / 100 kΩ divider, which scales the terminal voltage by one third to suit the ESP32 ADC; a 100 nF capacitor at the divider output limits noise. The LM35 provides 10 mV/°C and is read by a second ADC channel.

### 2.4 Undervoltage reference

A 2.80 V reference is derived from the 3.3 V rail by R7 (220 Ω) and R8 (1.232 kΩ):

```math
V_{ref} = 3.3 \times \frac{1232}{220 + 1232} \approx 2.80\ \mathrm{V}
```

Comparison of the cell voltage with this reference supplies an undervoltage flag to the ESP32 that is separate from the ADC reading.

### 2.5 Pin assignment

| Signal | ESP32 GPIO |
|---|---|
| I2C SDA, SCL (INA219 and OLED) | 21, 22 |
| Discharge PWM | 26 |
| Relay control | 13 |
| Undervoltage flag | 27 |
| Cell voltage (ADC) | 34 |
| Temperature (ADC) | 35 |
| Buttons: select, up, down | 25, 32, 33 |

## 3. Measurement Method

Capacity is obtained by Coulomb counting. With current samples *I<sub>k</sub>* in mA, cell voltage samples *V<sub>k</sub>* in V and a sampling interval Δ*t* in hours, the delivered charge and energy are accumulated by rectangular integration:

```math
Q = \sum_k |I_k|\,\Delta t \quad [\mathrm{mAh}]
\qquad
E = \sum_k V_k\,\frac{I_k}{1000}\,\Delta t \quad [\mathrm{Wh}]
```

Samples are taken every 300 ms. Since the current is held nearly constant and a discharge lasts for hours, the rectangular rule is adequate for this purpose.

The capacity of a cell is the value of *Q* accumulated between the fully charged state and the 2.80 V cutoff. The result applies to the discharge current and temperature of the test, and comparisons between cells should be made under the same conditions.

## 4. Firmware Design

The firmware was written in C++ for the Arduino framework and runs as a cooperative loop in which sensor acquisition, display refresh and telemetry are scheduled on separate timers. Operation is organised as a state machine with a menu and three modes.

| Mode | Operation | Termination |
|---|---|---|
| Analyse | Displays cell voltage, current, temperature and estimated state of charge | User input |
| Charge | Connects the cell to the TP4056 and accumulates the charge supplied | Cell voltage reaches 4.10 V |
| Discharge | Enables the current sink and accumulates *Q* and *E* | Cell voltage reaches 2.80 V |

All power paths are switched off before any change of mode, so that the charge and discharge paths are not enabled together during a transition. The charge limit of 4.10 V lies below the 4.20 V termination voltage of the TP4056 [7] and serves as a conservative limit in firmware. Discharge ends when either the ADC reading or the undervoltage flag indicates the cutoff. Temperature is evaluated on every pass of the loop, and a reading of 40 °C or more during charge or discharge disables the power paths and returns the instrument to the menu. Button inputs are debounced with a 180 ms software window.

The principal libraries are Adafruit INA219 for the current monitor, U8g2 for the display and the Blynk library for telemetry.

## 5. Telemetry and Dashboard

### 5.1 Blynk

Readings are sent to Blynk once per second. The telemetry interval is longer than the sampling interval in order to limit network traffic without reducing the resolution of the integration.

| Virtual pin | Quantity |
|---|---|
| V0 | Cell voltage |
| V1 | Current |
| V2 | Temperature |
| V3 | Capacity (mAh) |
| V4 | Energy (Wh) |
| V5 | Status |
| V10 to V12 | Voltage, current and capacity history |

Completion of a charge and termination of a discharge are also recorded as Blynk events.

### 5.2 Browser dashboard

The browser dashboard displays the same quantities on the local network and allows the operating mode to be selected remotely. The page requests a JSON record from `/data` once per second and sends mode changes to `/control`. A browser capture of the page served by the ESP32 during a discharge run is given in [`docs/images/dashboard_esp32.jpg`](docs/images/dashboard_esp32.jpg).

A small Python server that implements the same two endpoints with simulated readings is included, so that the interface can be examined without the hardware. It requires Python 3 and no additional packages:

```bash
cd dashboard
python mock_server.py
```

The dashboard is then available at `http://127.0.0.1:8081`.

![Dashboard with simulated data](docs/images/dashboard_simulated.png)

*Figure 3. Browser dashboard in discharge mode, running on the simulated data source.*

## 6. Enclosure

The enclosure consists of a housing and a cover, with overall plan dimensions of 122 mm x 176 mm and a housing height of 40 mm. The cover has a rectangular opening giving access to the board, the end wall has a cutout for the USB connector, and the side walls are slotted for ventilation. Both parts are provided as STL files: [housing](hardware/enclosure/capacityx_housing.stl) and [cover](hardware/enclosure/capacityx_cover.stl).

![Enclosure model](hardware/enclosure/capacityx_enclosure.png)

*Figure 4. CAD model of the assembled enclosure.*

## 7. Prototype and Testing

The circuit was first assembled on breadboards to verify the sensor interfaces, menu operation and switching sequence (Figure 5). It was then transferred to zero PCB (Figure 1).

<p align="center">
  <img src="docs/images/breadboard_annotated.jpg" alt="Annotated breadboard prototype" width="560">
</p>

*Figure 5. Breadboard prototype with the principal modules labelled.*

Charge and discharge runs were carried out on commercially available lithium-ion cells. The instrument ended the runs at the programmed limits of 4.10 V on charge and 2.80 V on discharge, and readings were available on the OLED and over Wi-Fi while the tests were in progress. Figure 6 shows the local display during operation in Analyse mode.

<p align="center">
  <img src="docs/images/oled_analyse_mode.jpg" alt="OLED display in Analyse mode" width="420">
</p>

*Figure 6. OLED display in Analyse mode, showing voltage, current, temperature, state of charge and capacity.*

Additional photographs are available in [`docs/images`](docs/images).

## 8. Conclusion

A single-cell capacity tester was designed and built around an ESP32, with closed-loop discharge control, high-side current sensing and numerical integration of charge and energy. Voltage and temperature limits are supervised throughout a test, and the results can be followed on the instrument or remotely. The design draws on coursework in measurements, instrumentation and microcontrollers, and gives a compact example of how these subjects combine in a working instrument.

## Repository Contents

| Path | Contents |
|---|---|
| [`hardware/schematic`](hardware/schematic) | Circuit schematic in PDF, SVG and PNG form |
| [`hardware/enclosure`](hardware/enclosure) | STL files for the housing and cover, with CAD render |
| [`dashboard`](dashboard) | Browser dashboard and simulated data server |
| [`docs/images`](docs/images) | Prototype photographs and dashboard captures |

## Authors

Palash Kewaliya, Garima Pradhan, Harshwardhan Kolhekar and Sanskar Loharkar

Department of Electrical Engineering, Sardar Patel College of Engineering, Mumbai

## References

1. J. S. Edge et al., "Lithium ion battery degradation: what you need to know," *Physical Chemistry Chemical Physics*, vol. 23, no. 14, pp. 8200-8221, 2021. [doi:10.1039/D1CP00359C](https://doi.org/10.1039/D1CP00359C)
2. Espressif Systems, "ESP32 Technical Reference Manual." [Online](https://www.espressif.com/sites/default/files/documentation/esp32_technical_reference_manual_en.pdf)
3. Texas Instruments, "INA219 Zero-Drift, Bidirectional Current/Power Monitor With I2C Interface," datasheet. [Online](https://www.ti.com/lit/ds/symlink/ina219.pdf)
4. Texas Instruments, "LM358 Dual Operational Amplifier," datasheet. [Online](https://www.ti.com/lit/ds/symlink/lm358.pdf)
5. Infineon Technologies, "IRL540N Power MOSFET," datasheet.
6. Texas Instruments, "LM35 Precision Centigrade Temperature Sensors," datasheet. [Online](https://www.ti.com/lit/ds/symlink/lm35.pdf)
7. Nanjing Top Power ASIC Corp., "TP4056: 1A Standalone Linear Li-Ion Battery Charger with Thermal Regulation," datasheet.
