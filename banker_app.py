
"""
Modern Banker's Algorithm Simulator (CustomTkinter)
Save as banker_ui.py and run.
Requires: pip install customtkinter
"""

import threading
import math
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox

# ---------- Config ----------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

NUM_PROCESSES = 4   # default processes (UI can adjust)
NUM_RESOURCES = 3   # default resources

# Color helpers
def lerp_color(a, b, t):
    """Linearly interpolate between two hex colors (a -> b) by t in [0..1]"""
    a = a.lstrip('#'); b = b.lstrip('#')
    ai = int(a, 16); bi = int(b, 16)
    ar = (ai >> 16) & 0xFF; ag = (ai >> 8) & 0xFF; ab = ai & 0xFF
    br = (bi >> 16) & 0xFF; bg = (bi >> 8) & 0xFF; bb = bi & 0xFF
    rr = int(ar + (br-ar)*t); rg = int(ag + (bg-ag)*t); rb = int(ab + (bb-ab)*t)
    return f'#{rr:02x}{rg:02x}{rb:02x}'

# ---------- UI ----------
class BankerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Banker's Algorithm — Neon Simulator")
        self.geometry("980x700")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # State
        self.n = NUM_PROCESSES
        self.m = NUM_RESOURCES
        self.entries_alloc = []
        self.entries_max = []
        self.entries_avail = []
        self.process_frames = []
        self.animation_handles = {}
        self.is_running = False

        # Layout
        self.build_header()
        self.build_controls()
        self.build_matrix_area()
        self.build_visual_area()
        self.build_footer()

        # Autofill sample for quick testing
        self.autofill_example()

    def build_header(self):
        header = ctk.CTkFrame(self, height=70, corner_radius=0)
        header.pack(fill="x", padx=12, pady=(12,8))
        title = ctk.CTkLabel(header, text="Banker's Algorithm — Visual Simulator", font=ctk.CTkFont(size=20, weight="bold"))
        title.pack(side="left", padx=10)
        subtitle = ctk.CTkLabel(header, text="Dark neon UI • Smooth animations • Non-blocking", font=ctk.CTkFont(size=12))
        subtitle.pack(side="left", padx=14)

    def build_controls(self):
        ctrl = ctk.CTkFrame(self, height=80)
        ctrl.pack(fill="x", padx=12, pady=6)

        left = ctk.CTkFrame(ctrl)
        left.pack(side="left", padx=8)

        # Process / Resource selectors
        lbl = ctk.CTkLabel(left, text="Processes:", anchor="w")
        lbl.grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.proc_spin = ctk.CTkComboBox(left, values=[str(i) for i in range(2,9)], width=80)
        self.proc_spin.set(str(self.n))
        self.proc_spin.grid(row=0, column=1, padx=6, pady=6)

        lbl2 = ctk.CTkLabel(left, text="Resources:", anchor="w")
        lbl2.grid(row=0, column=2, sticky="w", padx=6, pady=6)
        self.res_spin = ctk.CTkComboBox(left, values=[str(i) for i in range(1,6)], width=80)
        self.res_spin.set(str(self.m))
        self.res_spin.grid(row=0, column=3, padx=6, pady=6)

        apply_btn = ctk.CTkButton(left, text="Apply", command=self.apply_grid_change)
        apply_btn.grid(row=0, column=4, padx=8, pady=6)

        # Right side actions
        right = ctk.CTkFrame(ctrl)
        right.pack(side="right", padx=8)
        run_btn = ctk.CTkButton(right, text="Run Algorithm", command=self.on_run, width=160)
        run_btn.grid(row=0, column=0, padx=6, pady=6)
        step_btn = ctk.CTkButton(right, text="Animate Only (no compute)", command=self.demo_animation, width=160)
        step_btn.grid(row=0, column=1, padx=6, pady=6)
        reset_btn = ctk.CTkButton(right, text="Reset", command=self.reset_all, width=110, fg_color="#777777")
        reset_btn.grid(row=0, column=2, padx=6, pady=6)

        sample_btn = ctk.CTkButton(right, text="Sample Input", command=self.autofill_example, width=120, fg_color="#2b8fbd")
        sample_btn.grid(row=0, column=3, padx=6, pady=6)

    def build_matrix_area(self):
        area = ctk.CTkFrame(self)
        area.pack(fill="x", padx=12, pady=(6,8))

        # Labels
        alloc_lbl = ctk.CTkLabel(area, text="Allocation Matrix", font=ctk.CTkFont(size=14, weight="bold"))
        alloc_lbl.grid(row=0, column=0, padx=12, pady=6, sticky="w")
        max_lbl = ctk.CTkLabel(area, text="Max Matrix", font=ctk.CTkFont(size=14, weight="bold"))
        max_lbl.grid(row=0, column=1, padx=12, pady=6, sticky="w")
        avail_lbl = ctk.CTkLabel(area, text="Available Vector", font=ctk.CTkFont(size=14, weight="bold"))
        avail_lbl.grid(row=0, column=2, padx=12, pady=6, sticky="w")

        # Frames for matrices
        self.alloc_frame = ctk.CTkFrame(area)
        self.alloc_frame.grid(row=1, column=0, padx=12, pady=6)
        self.max_frame = ctk.CTkFrame(area)
        self.max_frame.grid(row=1, column=1, padx=12, pady=6)
        self.avail_frame = ctk.CTkFrame(area)
        self.avail_frame.grid(row=1, column=2, padx=12, pady=6, sticky="n")

        self.build_matrices(self.n, self.m)

    def build_matrices(self, n, m):
        # Destroy old entries if any
        for w in self.alloc_frame.winfo_children():
            w.destroy()
        for w in self.max_frame.winfo_children():
            w.destroy()
        for w in self.avail_frame.winfo_children():
            w.destroy()
        self.entries_alloc = []
        self.entries_max = []
        self.entries_avail = []

        # Column headers
        for j in range(m):
            c = ctk.CTkLabel(self.alloc_frame, text=f"R{j}", width=40)
            c.grid(row=0, column=j+1, padx=4, pady=2)
            c2 = ctk.CTkLabel(self.max_frame, text=f"R{j}", width=40)
            c2.grid(row=0, column=j+1, padx=4, pady=2)

        for i in range(n):
            r_lbl = ctk.CTkLabel(self.alloc_frame, text=f"P{i}", width=40)
            r_lbl.grid(row=i+1, column=0, padx=4, pady=4)
            r2_lbl = ctk.CTkLabel(self.max_frame, text=f"P{i}", width=40)
            r2_lbl.grid(row=i+1, column=0, padx=4, pady=4)

            row_alloc = []
            row_max = []
            for j in range(m):
                e1 = ctk.CTkEntry(self.alloc_frame, width=52, justify="center")
                e1.grid(row=i+1, column=j+1, padx=4, pady=4)
                row_alloc.append(e1)

                e2 = ctk.CTkEntry(self.max_frame, width=52, justify="center")
                e2.grid(row=i+1, column=j+1, padx=4, pady=4)
                row_max.append(e2)

            self.entries_alloc.append(row_alloc)
            self.entries_max.append(row_max)

        # Available entries
        for j in range(m):
            a = ctk.CTkEntry(self.avail_frame, width=70, justify="center")
            a.grid(row=j, column=0, padx=6, pady=6)
            lbl = ctk.CTkLabel(self.avail_frame, text=f"R{j}")
            lbl.grid(row=j, column=1, padx=6, pady=6)
            self.entries_avail.append(a)

    def build_visual_area(self):
        vis = ctk.CTkFrame(self, height=300)
        vis.pack(fill="x", padx=12, pady=(8,6))
        top = ctk.CTkFrame(vis)
        top.pack(fill="x", padx=10, pady=8)
        self.process_strip = ctk.CTkFrame(top)
        self.process_strip.pack(fill="x", padx=12, pady=6)

        # timeline area
        self.timeline = ctk.CTkLabel(vis, text="Safe Sequence Timeline:", anchor="w", font=ctk.CTkFont(size=12, weight="bold"))
        self.timeline.pack(fill="x", padx=16)
        self.timeline_canvas = tk.Canvas(vis, height=80, bg="#121212", highlightthickness=0)
        self.timeline_canvas.pack(fill="x", padx=16, pady=8)

        self.build_process_boxes(self.n)

    def build_process_boxes(self, n):
        # Destroy if exists
        for w in self.process_strip.winfo_children():
            w.destroy()
        self.process_frames = []
        for i in range(n):
            frm = ctk.CTkFrame(self.process_strip, width=120, height=80, corner_radius=10, fg_color="#262626")
            frm.pack(side="left", padx=16, pady=6)
            lbl = ctk.CTkLabel(frm, text=f"P{i}", font=ctk.CTkFont(size=16, weight="bold"))
            lbl.place(relx=0.5, rely=0.3, anchor="center")
            status = ctk.CTkLabel(frm, text="Waiting", font=ctk.CTkFont(size=11))
            status.place(relx=0.5, rely=0.65, anchor="center")
            # store widget references
            self.process_frames.append({"frame": frm, "label": lbl, "status": status, "index": i, "color_t": 0.0})

    def build_footer(self):
        footer = ctk.CTkFrame(self, height=80)
        footer.pack(fill="x", padx=12, pady=(6,12))
        self.result_label = ctk.CTkLabel(footer, text="Status: Idle", anchor="w", font=ctk.CTkFont(size=14))
        self.result_label.pack(side="left", padx=12)
        hint = ctk.CTkLabel(footer, text="Tip: Use Sample Input or tweak matrices then click Run.", font=ctk.CTkFont(size=11))
        hint.pack(side="right", padx=12)

    # ---------- Controls ----------
    def apply_grid_change(self):
        try:
            new_n = int(self.proc_spin.get())
            new_m = int(self.res_spin.get())
            if new_n < 2 or new_m < 1:
                raise ValueError
            self.n = new_n
            self.m = new_m
            # rebuild matrices and visuals
            self.build_matrices(self.n, self.m)
            self.build_process_boxes(self.n)
            self.timeline_canvas.delete("all")
            self.result_label.configure(text="Status: Grid updated.")
        except Exception:
            messagebox.showerror("Invalid", "Enter valid integers for processes/resources.")

    def get_matrices(self):
        try:
            allocation = [[int(self.entries_alloc[i][j].get() or "0") for j in range(self.m)] for i in range(self.n)]
            maximum = [[int(self.entries_max[i][j].get() or "0") for j in range(self.m)] for i in range(self.n)]
            available = [int(self.entries_avail[j].get() or "0") for j in range(self.m)]
            # validate non-negative and allocation <= max
            for i in range(self.n):
                for j in range(self.m):
                    if allocation[i][j] < 0 or maximum[i][j] < 0 or available[j] < 0:
                        raise ValueError("negative")
                    if allocation[i][j] > maximum[i][j]:
                        raise ValueError("alloc>max")
            return allocation, maximum, available
        except ValueError as e:
            messagebox.showerror("Input error", "Please ensure all entries are non-negative integers and allocation <= max for each cell.")
            return None, None, None

    # ---------- Algorithm (no UI blocking) ----------
    def banker_safe_sequence(self, allocation, maximum, available):
        n, m = self.n, self.m
        need = [[maximum[i][j] - allocation[i][j] for j in range(m)] for i in range(n)]
        work = available.copy()
        finish = [False]*n
        safe_seq = []

        while len(safe_seq) < n:
            allocated = False
            for i in range(n):
                if not finish[i] and all(need[i][j] <= work[j] for j in range(m)):
                    # simulate allocation
                    for j in range(m):
                        work[j] += allocation[i][j]
                    safe_seq.append(i)
                    finish[i] = True
                    allocated = True
            if not allocated:
                break

        is_safe = (len(safe_seq) == n)
        return is_safe, safe_seq

    # ---------- Animations ----------
    def clear_timeline(self):
        self.timeline_canvas.delete("all")

    def draw_timeline_sequence(self, seq):
        self.clear_timeline()
        w = self.timeline_canvas.winfo_width()
        if w < 50:
            w = int(self.timeline_canvas['width'])
        n = len(seq)
        pad = 20
        radius = 20
        total_w = n * (radius*2 + 30)
        start_x = max(pad, (w - total_w)//2)
        y = 40
        for idx, p in enumerate(seq):
            x = start_x + idx*(radius*2 + 30)
            # circle
            self.timeline_canvas.create_oval(x, y-radius, x+radius*2, y+radius, fill="#00b300", outline="")
            self.timeline_canvas.create_text(x+radius, y, text=f"P{p}", fill="black", font=("Helvetica", 12, "bold"))
            if idx < n-1:
                self.timeline_canvas.create_line(x+radius*2+5, y, x+radius*2+25, y, width=3, fill="#888")

    def pulse_process(self, proc_idx, target="running", step=0):
        """Animate a single process frame by lerping color; non-blocking using after"""
        pf = self.process_frames[proc_idx]
        frame = pf["frame"]
        t = pf["color_t"]
        # choose base colors
        if target == "running":
            start = "#262626"
            end = "#0078d7"   # blue pulse
        elif target == "safe":
            start = "#262626"
            end = "#00b300"   # green
        elif target == "unsafe":
            start = "#262626"
            end = "#ff3333"   # red
        else:
            start = "#262626"
            end = "#777777"

        # increment t toward 1.0
        t = min(1.0, t + 0.12)
        color = lerp_color(start, end, t)
        frame.configure(fg_color=color)
        # update stored
        pf["color_t"] = t

        if t < 1.0:
            handle = self.after(70, lambda: self.pulse_process(proc_idx, target))
            self.animation_handles[f"pulse_{proc_idx}"] = handle
        else:
            # hold briefly, then optionally revert when "safe"
            # if safe -> keep green; if running -> after some time will be turned safe by caller
            return

    def reset_process_colors(self):
        for pf in self.process_frames:
            pf["frame"].configure(fg_color="#262626")
            pf["status"].configure(text="Waiting")
            pf["color_t"] = 0.0

    # ---------- Button actions ----------
    def on_run(self):
        if self.is_running:
            return
        allocation, maximum, available = self.get_matrices()
        if allocation is None:
            return
        self.result_label.configure(text="Status: Computing safe sequence...")
        self.is_running = True
        # run algorithm in background thread
        t = threading.Thread(target=self.run_and_animate, args=(allocation, maximum, available), daemon=True)
        t.start()

    def run_and_animate(self, allocation, maximum, available):
        # compute safe sequence (fast)
        is_safe, seq = self.banker_safe_sequence(allocation, maximum, available)

        # schedule UI animation on main thread
        if is_safe:
            self.after(50, lambda: self.animate_safe_sequence(seq))
        else:
            self.after(50, lambda: self.animate_unsafe(seq))
        self.is_running = False

    def animate_safe_sequence(self, seq):
        # seq is list of process indices
        self.reset_process_colors()
        self.draw_timeline_sequence(seq)
        self.result_label.configure(text="Status: Found SAFE sequence. Animating...")
        delay = 0
        for idx_i, pidx in enumerate(seq):
            # schedule running pulse
            self.after(delay, lambda p=pidx: self.start_pulse_and_mark(p, "running"))
            # schedule finish (turn green)
            delay += 900
            self.after(delay, lambda p=pidx: self.start_pulse_and_mark(p, "safe", keep=True))
            delay += 300
        # final message
        final_text = "Status: SAFE ✔  Sequence: " + " → ".join([f"P{p}" for p in seq])
        self.after(delay+200, lambda: self.result_label.configure(text=final_text))
        self.after(delay+220, lambda: messagebox.showinfo("Safe", f"✅ System is SAFE!\nSafe sequence: {' → '.join(['P'+str(p) for p in seq])}"))

    def animate_unsafe(self, seq):
        # seq is partial (maybe empty)
        self.reset_process_colors()
        # mark those found in partial seq as green, others red
        self.draw_timeline_sequence(seq)
        for i in range(self.n):
            if i in seq:
                self.start_pulse_and_mark(i, "safe", keep=True)
            else:
                self.start_pulse_and_mark(i, "unsafe", keep=True)
        self.result_label.configure(text="Status: UNSAFE ⚠  (Partial sequence shown)")
        messagebox.showwarning("Unsafe", "⚠ System is in an UNSAFE state. Partial sequence (if any) was highlighted.")

    def start_pulse_and_mark(self, pidx, mode, keep=False):
        # set status text
        pf = self.process_frames[pidx]
        txt = "Running" if mode == "running" else ("Finished" if mode == "safe" else "Unsafe")
        pf["status"].configure(text=txt)
        # cancel previous pulse if any
        key = f"pulse_{pidx}"
        if key in self.animation_handles:
            try:
                self.after_cancel(self.animation_handles[key])
            except Exception:
                pass
        # start pulse
        pf["color_t"] = 0.0
        self.pulse_process(pidx, target=mode)
        # if keep==False and mode is running, restore to waiting after some time
        if mode == "running" and not keep:
            self.after(1200, lambda: pf["status"].configure(text="Waiting"))

    def demo_animation(self):
        # simple demo: pulse all processes sequentially
        self.reset_process_colors()
        seq = list(range(self.n))
        self.draw_timeline_sequence(seq)
        delay = 0
        for p in seq:
            self.after(delay, lambda p=p: self.start_pulse_and_mark(p, "running"))
            delay += 800
            self.after(delay, lambda p=p: self.start_pulse_and_mark(p, "safe", keep=True))
            delay += 300
        self.after(delay+100, lambda: self.result_label.configure(text="Status: Demo completed."))

    def reset_all(self):
        # cancel animations
        for k, v in list(self.animation_handles.items()):
            try:
                self.after_cancel(v)
            except Exception:
                pass
        self.animation_handles.clear()
        self.reset_process_colors()
        self.clear_timeline()
        self.result_label.configure(text="Status: Reset complete.")
        # clear entries
        for i in range(self.n):
            for j in range(self.m):
                try:
                    self.entries_alloc[i][j].delete(0, tk.END)
                    self.entries_max[i][j].delete(0, tk.END)
                except Exception:
                    pass
        for j in range(self.m):
            try:
                self.entries_avail[j].delete(0, tk.END)
            except Exception:
                pass

    def autofill_example(self):
        # small example with safe sequence
        # adjust grid to desired size for sample
        if self.n < 3 or self.m < 3:
            self.proc_spin.set("4")
            self.res_spin.set("3")
            self.apply_grid_change()

        # Example allocation, max, avail for n=4, m=3
        sample_alloc = [
            [0, 1, 0],
            [2, 0, 0],
            [3, 0, 2],
            [2, 1, 1],
        ]
        sample_max = [
            [7, 5, 3],
            [3, 2, 2],
            [9, 0, 2],
            [4, 2, 2],
        ]
        sample_avail = [3, 3, 2]

        # Fill into entries (handle size differences)
        for i in range(self.n):
            for j in range(self.m):
                try:
                    val = sample_alloc[i][j] if i < len(sample_alloc) and j < len(sample_alloc[i]) else 0
                    self.entries_alloc[i][j].delete(0, tk.END)
                    self.entries_alloc[i][j].insert(0, str(val))
                except Exception:
                    pass
                try:
                    val2 = sample_max[i][j] if i < len(sample_max) and j < len(sample_max[i]) else 0
                    self.entries_max[i][j].delete(0, tk.END)
                    self.entries_max[i][j].insert(0, str(val2))
                except Exception:
                    pass
        for j in range(self.m):
            try:
                self.entries_avail[j].delete(0, tk.END)
                self.entries_avail[j].insert(0, str(sample_avail[j] if j < len(sample_avail) else 0))
            except Exception:
                pass
        self.result_label.configure(text="Status: Sample input loaded. Click Run.")

    def on_close(self):
        # cancel pending after callbacks to avoid errors
        for k, v in list(self.animation_handles.items()):
            try:
                self.after_cancel(v)
            except Exception:
                pass
        self.destroy()

# ---------- Run ----------
if __name__ == "__main__":
    try:
        app = BankerApp()
        app.mainloop()
    except ModuleNotFoundError as e:
        import tkinter as tk
        tk.messagebox.showerror("Missing Dependency", "The 'customtkinter' package is required.\nInstall with:\n\npip install customtkinter")

