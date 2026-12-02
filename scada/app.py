"""Display production-line status, inspection results, statistics, and PLC tags."""
import argparse
import json
import threading
import tkinter as tk
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")                                       # let matplotlib draw inside a Tkinter widget
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image, ImageTk

import config
from plc.plc_sim import CAMERA_POS, REJECT_POS, PlcSimulator, find_images, make_inspector, random_inspector

GREEN, RED, GREY, AMBER = "#2e9e4f", "#d64545", "#9aa0a6", "#e0a100"
BELT_X0, BELT_X1, BELT_Y = 40, 840, 170                       # belt geometry on the canvas (pixels)


class App(tk.Tk):
    def __init__(self, sim, demo):
        super().__init__()
        self.sim, self.demo, self._tick = sim, demo, 0
        self.title("Production line SCADA - AI inspection" + (" [DEMO: random inspector]" if demo else ""))
        self.geometry("1000x640")
        self.nb = ttk.Notebook(self); self.nb.pack(fill="both", expand=True)
        self.build_main(); self.build_process1(); self.build_process2(); self.build_stats(); self.build_plc(); self.build_log()
        self.refresh()

    def tab(self, title):
        f = ttk.Frame(self.nb); self.nb.add(f, text=title); return f

    # Build the main status screen and its controls.
    def build_main(self):
        f = self.tab("Main")
        ttk.Label(f, text="AI Quality Inspection Line", font=("Segoe UI", 20, "bold")).pack(pady=10)
        self.lamp = tk.Canvas(f, width=60, height=60, highlightthickness=0); self.lamp.pack()
        self.lamp_dot = self.lamp.create_oval(5, 5, 55, 55, fill=GREY)
        self.status_lbl = ttk.Label(f, text="STOPPED", font=("Segoe UI", 14)); self.status_lbl.pack()
        row = ttk.Frame(f); row.pack(pady=20)
        self.tiles = {}
        for key, title in (("Cnt_Total", "Total"), ("Cnt_Good", "Good"), ("Cnt_Defect", "Defective")):
            box = ttk.LabelFrame(row, text=title); box.pack(side="left", padx=15)
            self.tiles[key] = ttk.Label(box, text="0", font=("Segoe UI", 28, "bold"), width=6, anchor="center"); self.tiles[key].pack(padx=10, pady=5)
        bt = ttk.Frame(f); bt.pack(pady=10)
        ttk.Button(bt, text="START", command=lambda: self.press("Start_Btn")).pack(side="left", padx=8)
        ttk.Button(bt, text="STOP", command=lambda: self.press("Stop_Btn")).pack(side="left", padx=8)
        ttk.Button(bt, text="E-STOP", command=lambda: self.sim.set_tag("E_Stop", True)).pack(side="left", padx=8)
        ttk.Button(bt, text="Release E-Stop", command=lambda: self.sim.set_tag("E_Stop", False)).pack(side="left", padx=8)
        ttk.Button(bt, text="Reset counters", command=self.sim.reset_counters).pack(side="left", padx=8)
        nav = ttk.Frame(f); nav.pack(pady=20)
        for i, name in ((1, "Process: conveyor"), (2, "Process: AI inspection"), (3, "Statistics"), (4, "PLC simulation"), (5, "Log")):
            ttk.Button(nav, text=name, command=lambda i=i: self.nb.select(i)).pack(side="left", padx=5)

    def press(self, tag):
        threading.Thread(target=self.sim.pulse, args=(tag,), daemon=True).start()   # pulse() sleeps -> keep it off the GUI thread

    # Build and draw the conveyor animation.
    def build_process1(self):
        f = self.tab("Process: conveyor")
        self.cv = tk.Canvas(f, width=900, height=340, bg="white"); self.cv.pack(padx=10, pady=10)
        self.info1 = ttk.Label(f, text=""); self.info1.pack()

    def draw_process1(self, tags, parts):
        c = self.cv; c.delete("all")
        c.create_rectangle(BELT_X0, BELT_Y, BELT_X1, BELT_Y + 40, fill="#555" if tags["Conveyor_Run"] else "#999", outline="")   # belt
        x = lambda p: BELT_X0 + p * (BELT_X1 - BELT_X0)
        cam = x(CAMERA_POS); c.create_rectangle(cam - 25, 60, cam + 25, 100, fill=AMBER if tags["Camera_Trigger"] else GREY)         # camera
        c.create_text(cam, 45, text="Camera + AI"); c.create_line(cam, 100, cam, BELT_Y, dash=(3, 3))
        rj = x(REJECT_POS); ext = 30 if tags["Reject_Cyl"] else 0                                                                      # cylinder
        c.create_rectangle(rj - 12, 60, rj + 12, 100 + ext, fill=RED if tags["Reject_Cyl"] else GREY); c.create_text(rj, 45, text="Reject cylinder")
        for p in parts:                                                                                                                # parts
            col = GREY if not p["done"] else (RED if p["defect"] else GREEN)
            c.create_rectangle(x(p["pos"]) - 14, BELT_Y - 28, x(p["pos"]) + 14, BELT_Y, fill=col, outline="black")
        if tags["E_Stop"]: c.create_text(450, 280, text="EMERGENCY STOP", fill=RED, font=("Segoe UI", 22, "bold"))
        self.info1.config(text=f"Conveyor_Run={tags['Conveyor_Run']}   Camera_Trigger={tags['Camera_Trigger']}   Reject_Cyl={tags['Reject_Cyl']}")

    # Build the image-inspection result screen.
    def build_process2(self):
        f = self.tab("Process: AI inspection")
        self.img_lbl = ttk.Label(f); self.img_lbl.pack(pady=10)
        self.res_lbl = ttk.Label(f, text="no part inspected yet", font=("Segoe UI", 22, "bold")); self.res_lbl.pack()
        self.conf_bar = ttk.Progressbar(f, length=400, maximum=100); self.conf_bar.pack(pady=8)
        self.conf_lbl = ttk.Label(f, text="confidence: -"); self.conf_lbl.pack()
        self._shown = None

    def draw_process2(self, tags):
        path = self.sim.last_image
        if path and path != self._shown:                       # only reload the picture when it changed
            self._shown = path
            try:
                im = Image.open(path).convert("RGB"); im.thumbnail((320, 320))
                self._photo = ImageTk.PhotoImage(im)           # keep a reference or Tkinter garbage-collects the image!
                self.img_lbl.config(image=self._photo)
            except OSError:
                pass
        if tags["Last_Label"] != "-":
            defect = tags["Last_Label"].lower() not in config.GOOD_LABELS
            self.res_lbl.config(text=f"{tags['Last_Label'].upper()}  ->  {'REJECT' if defect else 'PASS'}", foreground=RED if defect else GREEN)
            self.conf_bar["value"] = tags["Last_Conf"] * 100; self.conf_lbl.config(text=f"confidence: {tags['Last_Conf']:.1%}")

    # Build charts and display evaluation metrics.
    def build_stats(self):
        f = self.tab("Statistics")
        self.fig = Figure(figsize=(9, 5.5), dpi=100)
        self.ax1, self.ax2, self.ax3 = (self.fig.add_subplot(2, 2, 1), self.fig.add_subplot(2, 2, 2), self.fig.add_subplot(2, 2, 3))
        self.ax4 = self.fig.add_subplot(2, 2, 4); self.ax4.axis("off")
        self.canvas = FigureCanvasTkAgg(self.fig, master=f); self.canvas.get_tk_widget().pack(fill="both", expand=True)
        mfile = config.ARTIFACTS / "metrics.json"                          # written by ai/evaluate.py
        self.metrics = json.loads(mfile.read_text()) if mfile.exists() else None

    def draw_stats(self, tags, history):
        for a in (self.ax1, self.ax2, self.ax3): a.clear()
        self.ax1.bar(["Good", "Defect"], [tags["Cnt_Good"], tags["Cnt_Defect"]], color=[GREEN, RED]); self.ax1.set_title("Parts produced")
        conf = [h[2] for h in history[-50:]]
        self.ax2.plot(conf, marker=".", color="#3a6ea5"); self.ax2.set_ylim(0, 1.05); self.ax2.set_title("AI confidence (last 50)")
        self.ax3.set_title("Model confusion matrix (validation)")
        if self.metrics:
            cm = self.metrics["confusion_matrix"]; self.ax3.imshow(cm, cmap="Blues")
            for i, r in enumerate(cm):
                for j, v in enumerate(r): self.ax3.text(j, i, v, ha="center", va="center")
            self.ax3.set_xticks(range(len(cm))); self.ax3.set_xticklabels(self.metrics["class_names"]); self.ax3.set_yticks(range(len(cm))); self.ax3.set_yticklabels(self.metrics["class_names"])
            txt = f"Validation accuracy: {self.metrics['accuracy']:.1%}\nROC AUC: {self.metrics['auc']:.3f}"
        else:
            txt = "No metrics yet.\nRun: python -m ai.evaluate"
        total = max(tags["Cnt_Total"], 1)
        self.ax4.clear(); self.ax4.axis("off")
        self.ax4.text(0, .8, txt + f"\n\nLive defect rate: {tags['Cnt_Defect'] / total:.1%}", va="top", fontsize=12)
        self.fig.tight_layout(); self.canvas.draw_idle()

    # Display PLC tags and allow selected inputs to be forced.
    def build_plc(self):
        f = self.tab("PLC simulation")
        ttk.Label(f, text="Tag table (like TIA Portal) - values update live. Force inputs with the checkboxes.").pack(pady=6)
        self.tree = ttk.Treeview(f, columns=("name", "value"), show="headings", height=12)
        self.tree.heading("name", text="Tag"); self.tree.heading("value", text="Value"); self.tree.pack(padx=10, fill="x")
        self.force = {}
        row = ttk.Frame(f); row.pack(pady=10)
        for tag in ("Start_Btn", "Stop_Btn", "E_Stop"):
            v = tk.BooleanVar(); self.force[tag] = v
            ttk.Checkbutton(row, text=f"force {tag}", variable=v, command=lambda t=tag: self.sim.set_tag(t, self.force[t].get())).pack(side="left", padx=8)
        ttk.Label(f, text="Logic:  Conveyor_Run = (Start_Btn OR Conveyor_Run) AND NOT Stop_Btn AND NOT E_Stop     (seal-in circuit)").pack(pady=6)

    def draw_plc(self, tags):
        if not self.tree.get_children():
            for k in tags: self.tree.insert("", "end", iid=k, values=(k, tags[k]))
        for k, v in tags.items(): self.tree.item(k, values=(k, round(v, 3) if isinstance(v, float) else v))

    # Display recent inspection events.
    def build_log(self):
        f = self.tab("Log")
        self.log = tk.Text(f, height=25, state="disabled"); self.log.pack(fill="both", expand=True, padx=10, pady=10)

    def draw_log(self, events):
        self.log.config(state="normal"); self.log.delete("1.0", "end"); self.log.insert("end", "\n".join(reversed(events))); self.log.config(state="disabled")

    # Refresh the displayed values on a regular interval.
    def refresh(self):
        tags, parts, history, events = self.sim.snapshot()
        run, es = tags["Conveyor_Run"], tags["E_Stop"]
        self.lamp.itemconfig(self.lamp_dot, fill=RED if es else (GREEN if run else GREY))
        self.status_lbl.config(text="EMERGENCY STOP" if es else ("RUNNING" if run else "STOPPED"))
        for k, lbl in self.tiles.items(): lbl.config(text=str(tags[k]))
        self.draw_process1(tags, parts); self.draw_process2(tags); self.draw_plc(tags)
        if self._tick % 5 == 0:                                # heavier redraws only once per second
            self.draw_stats(tags, history); self.draw_log(events)
        self._tick += 1
        self.after(200, self.refresh)                          # schedule the next refresh (no sleep() in GUI code!)

    def close(self):
        self.sim.stop_thread(); self.destroy()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--demo", action="store_true", help="random inspector instead of the AI model")
    a = ap.parse_args()
    images = find_images()
    if a.demo:
        inspector = random_inspector
        if not images:                                          # no dataset yet -> let the demo still show something
            print("Note: no images in data/raw - demo parts will have no picture")
            images = ["<no image>"]
    else:
        from ai.predict import Classifier                       # imported here so --demo works without PyTorch
        inspector = make_inspector(Classifier())
    sim = PlcSimulator(inspector, images); sim.start_thread()
    app = App(sim, a.demo); app.protocol("WM_DELETE_WINDOW", app.close); app.mainloop()


if __name__ == "__main__":
    main()
