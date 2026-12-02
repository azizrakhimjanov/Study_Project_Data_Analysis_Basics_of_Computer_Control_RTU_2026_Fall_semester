"""Simulate a conveyor inspection line and the PLC scan cycle that controls it."""
import random
import threading
import time
from collections import deque
from pathlib import Path

import config

CAMERA_POS, REJECT_POS, END_POS = 0.45, 0.75, 1.0   # positions along the belt (0 = start, 1 = end)


class PlcSimulator:
    def __init__(self, inspect_fn, image_paths, speed=0.18, spawn_every=2.0):
        """Set the inspection callback and the images used as simulated parts."""
        self.inspect_fn, self.images = inspect_fn, list(image_paths)
        self.speed, self.spawn_every = speed, spawn_every          # belt speed (fraction of belt / s), seconds between parts
        self.lock = threading.Lock()                               # GUI thread and PLC thread both touch the data
        # PLC-style input, output, and production-counter tags.
        self.tags = dict(Start_Btn=False, Stop_Btn=False, E_Stop=False,           # inputs
                         Conveyor_Run=False, Camera_Trigger=False, Reject_Cyl=False,   # outputs
                         Cnt_Total=0, Cnt_Good=0, Cnt_Defect=0, Last_Label="-", Last_Conf=0.0)
        self.parts = []                                            # parts currently on the belt
        self.history = deque(maxlen=500)                           # (time, label, confidence, is_defect)
        self.events = deque(maxlen=200)                            # text log for the 'Additional window'
        self._since_spawn, self._reject_timer, self._thread, self._running = 0.0, 0.0, None, False
        self.last_image = None                                     # path of the last inspected picture (for the AI window)

    # Process one PLC scan cycle.
    def tick(self, dt):
        with self.lock:
            t = self.tags
            # Keep the conveyor running until Stop or Emergency Stop is activated.
            # The current run state is latched while the stop conditions remain inactive.
            t["Conveyor_Run"] = (t["Start_Btn"] or t["Conveyor_Run"]) and not t["Stop_Btn"] and not t["E_Stop"]
            t["Camera_Trigger"] = False
            if t["Conveyor_Run"] and self.images:
                self._since_spawn += dt
                if self._since_spawn >= self.spawn_every:          # a new part enters the belt
                    self._since_spawn = 0.0
                    self.parts.append({"pos": 0.0, "img": random.choice(self.images), "done": False, "defect": False, "label": "?", "conf": 0.0})
                for p in self.parts:
                    p["pos"] += self.speed * dt                    # move forward only while the conveyor runs
            for p in list(self.parts):                             # list(...) = safe copy, we remove items inside the loop
                if p["pos"] >= CAMERA_POS and not p["done"]:       # sensor sees the part -> trigger the camera + AI
                    t["Camera_Trigger"] = True
                    label, conf, defect = self.inspect_fn(p["img"])
                    p.update(done=True, defect=defect, label=label, conf=conf)
                    t["Last_Label"], t["Last_Conf"] = label, conf
                    self.last_image = p["img"]
                    self.history.append((time.time(), label, conf, defect))
                    self.events.append(f"{time.strftime('%H:%M:%S')}  inspected -> {label} ({conf:.0%})" + ("  -> REJECT" if defect else ""))
                if p["defect"] and p["pos"] >= REJECT_POS:         # defect part reaches the reject station
                    self._reject_timer = 0.4                       # cylinder extends for 0.4 s and pushes the part off
                    self.parts.remove(p); t["Cnt_Total"] += 1; t["Cnt_Defect"] += 1
                elif p["pos"] >= END_POS:                          # good part reaches the end of the belt
                    self.parts.remove(p); t["Cnt_Total"] += 1; t["Cnt_Good"] += 1
            t["Reject_Cyl"] = self._reject_timer > 0
            self._reject_timer = max(0.0, self._reject_timer - dt)

    # Methods called by the SCADA interface.
    def set_tag(self, name, value):
        with self.lock:
            self.tags[name] = value

    def pulse(self, name):                                         # momentary push-button: ON for one scan
        self.set_tag(name, True); time.sleep(0.12); self.set_tag(name, False)

    def reset_counters(self):
        with self.lock:
            self.tags.update(Cnt_Total=0, Cnt_Good=0, Cnt_Defect=0); self.history.clear()

    def snapshot(self):
        with self.lock:
            return dict(self.tags), [dict(p) for p in self.parts], list(self.history), list(self.events)

    # Run the scan cycle in a background thread at approximately 20 Hz.
    def start_thread(self):
        self._running = True
        def loop():
            last = time.time()
            while self._running:
                now = time.time(); self.tick(now - last); last = now; time.sleep(0.05)
        self._thread = threading.Thread(target=loop, daemon=True); self._thread.start()

    def stop_thread(self):
        self._running = False


def random_inspector(image_path):
    """Return a random inspection result for testing the interface without a model."""
    defect = random.random() < 0.2
    return ("defect" if defect else "good"), random.uniform(0.7, 0.99), defect


def make_inspector(classifier):
    """Adapt the classifier output to the callback format used by the simulator."""
    def inspect(image_path):
        label, conf = classifier.predict(image_path)
        return label, conf, classifier.is_defect(label)
    return inspect


def find_images(root=None, limit=200):
    root = Path(root or config.DATA_DIR)
    files = [f for f in root.rglob("*") if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}]
    random.shuffle(files)
    return files[:limit]
