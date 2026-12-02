# Part 1 – Project description (20 points)  — TEMPLATE, edit to match YOUR project

**Project name:** AI visual quality inspection of glass bangles on a conveyor (example – change if you use another dataset)

**a. Input signals** (what the PLC/computer reads)
| Signal | Type | Meaning |
|---|---|---|
| Start_Btn | digital | operator starts conveyor |
| Stop_Btn | digital | operator stops conveyor |
| E_Stop | digital | emergency stop (wins over everything) |
| Sensor_Camera | digital | photo-sensor: part is under the camera |
| Camera image | image (RGB) | picture of the part, input of the AI model |

**b. Output signals**
| Signal | Type | Meaning |
|---|---|---|
| Conveyor_Run | digital | motor contactor |
| Camera_Trigger | digital | take a picture |
| Reject_Cyl | digital | solenoid valve of the reject cylinder |
| Lamp green/red | digital | OK / defect indication |
| Cnt_Total, Cnt_Good, Cnt_Defect | integer | counters shown in SCADA |
| Last_Label, Last_Conf | string / real | AI result |

**c. Motion elements:** belt conveyor with electric motor; pneumatic cylinder that pushes defective parts off the belt.

**d. Task:** inspect every part automatically; pass good parts to the end of the belt, reject defective ones; show live statistics.

**e. Construction:** conveyor belt → photo-sensor + camera station (position 45 % of the belt) → reject station with cylinder (75 %) → end of belt. Computer with Python/PyTorch (AI + SCADA) connected to the PLC by OPC UA.

**f. (your own point – pick one):** operating modes (auto/manual) · safety concept · alarm list · energy/throughput estimate · technology used (Python, PyTorch, Tkinter, asyncua).
