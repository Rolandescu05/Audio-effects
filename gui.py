"""Tkinter user interface."""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import audio_io
import recorder
from chain import apply_chain
from effects import ALL_EFFECTS
from presets import PRESETS
import theme

PAD_X = 24


class EffectPanel(tk.Frame):
    """Effect name, on/off switch and one slider per parameter."""

    def __init__(self, master, effect_cls):
        super().__init__(master, bg=theme.BG)
        self.effect = effect_cls()
        self.enabled = tk.BooleanVar(value=False)

        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", pady=(0, 4))
        tk.Label(header, text=effect_cls.name, bg=theme.BG, fg=theme.TEXT,
                 font=theme.FONT_SECTION).pack(side="left")
        theme.ToggleSwitch(header, self.enabled).pack(side="right")

        self.sliders = []
        for param in effect_cls.params:
            slider = theme.Slider(
                self, param.label, param.minimum, param.maximum, param.resolution, param.default,
                command=lambda value, key=param.key: self.effect.set(key, value),
            )
            slider.pack(fill="x", pady=2)
            self.sliders.append(slider)

        self.enabled.trace_add("write", lambda *args: self._refresh())
        self._refresh()

    def apply_preset(self, values):
        """Enables the effect with `values` (others reset to default); None disables it."""
        values = values or {}
        for param, slider in zip(self.effect.params, self.sliders):
            slider.set(values.get(param.key, param.default))
        self.enabled.set(bool(values))

    def _refresh(self):
        for slider in self.sliders:
            slider.set_active(self.enabled.get())


class AudioEffectsApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("PSA – Audio Effects")
        self.root.minsize(900, 620)
        theme.apply_theme(root)
        self._set_initial_size()

        self.signal = None      # shape (samples, channels)
        self.sr = None
        self.source_name = None
        self.processed = None

        # Pack order matters: top, then bottom, then effects fill the middle.
        tk.Label(root, text="Audio Effects", bg=theme.BG, fg=theme.TEXT,
                 font=theme.FONT_TITLE).pack(anchor="w", padx=PAD_X, pady=(20, 14))
        self._build_source_section()
        self._divider()

        self.status = tk.StringVar(value="Load a file or record from the microphone.")
        tk.Label(root, textvariable=self.status, bg=theme.BG, fg=theme.TEXT_MUTED,
                 font=theme.FONT_SMALL, anchor="w").pack(side="bottom", fill="x", padx=PAD_X, pady=14)
        self._build_output_section()
        self._divider(side="bottom")

        self._build_effects_section()
        self._update_buttons()

    def _set_initial_size(self):
        """~80% of the screen (max 1280×800), centered."""
        screen_w, screen_h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        width = min(1280, int(screen_w * 0.8))
        height = min(800, int(screen_h * 0.8))
        x, y = (screen_w - width) // 2, (screen_h - height) // 3
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    # ---------- layout ----------

    def _divider(self, side="top"):
        theme.divider(self.root).pack(side=side, fill="x", padx=PAD_X, pady=18)

    def _build_source_section(self):
        section = theme.Section(self.root, "Source")
        section.pack(fill="x", padx=PAD_X)
        frame = section.body

        theme.RoundedButton(frame, "Load file…", self.load_file,
                            variant="primary").grid(row=0, column=0, padx=(0, 8))
        self.record_button = theme.RoundedButton(frame, "●  Record", self.record)
        self.record_button.grid(row=0, column=1)
        tk.Label(frame, text="seconds", bg=theme.BG, fg=theme.TEXT_MUTED,
                 font=theme.FONT_SMALL).grid(row=0, column=3, padx=(6, 0))
        self.record_seconds = tk.IntVar(value=5)
        ttk.Spinbox(frame, from_=1, to=30, width=3, textvariable=self.record_seconds,
                    style="Dark.TSpinbox", font=theme.FONT).grid(row=0, column=2, padx=(12, 0))

        self.source_info = tk.StringVar(value="No source loaded")
        tk.Label(frame, textvariable=self.source_info, bg=theme.BG, fg=theme.TEXT_MUTED,
                 font=theme.FONT).grid(row=0, column=4, sticky="w", padx=(32, 0))

        if not recorder.is_available():
            self.record_button.state(["disabled"])

    def _build_effects_section(self):
        section = theme.Section(self.root, "Effects")
        section.pack(fill="both", expand=True, padx=PAD_X)

        for name in reversed(list(PRESETS) + ["Reset"]):
            theme.RoundedButton(section.header, name, lambda n=name: self.apply_preset(n),
                                variant="ghost", height=28).pack(side="right")
        tk.Label(section.header, text="Presets:", bg=theme.BG, fg=theme.TEXT_MUTED,
                 font=theme.FONT_SMALL).pack(side="right", padx=(0, 4))

        # Effects go in grid columns 0, 2, 4; columns 1, 3 are fixed 48 px gaps
        # so the three effect columns stay exactly the same width.
        columns = 3
        for column in range(columns):
            section.body.columnconfigure(2 * column, weight=1, uniform="effects")
            if column:
                section.body.columnconfigure(2 * column - 1, minsize=48)
        self.panels = []
        for i, effect_cls in enumerate(ALL_EFFECTS):
            panel = EffectPanel(section.body, effect_cls)
            row, column = divmod(i, columns)
            panel.grid(row=row, column=2 * column, sticky="new", pady=(0 if row == 0 else 28, 0))
            self.panels.append(panel)

    def apply_preset(self, name):
        preset = PRESETS.get(name, {})
        for panel in self.panels:
            panel.apply_preset(preset.get(panel.effect.name))
        if name in PRESETS:
            self.status.set(f"Preset “{name}” applied. Press “▶ Processed” to listen.")
        else:
            self.status.set("All effects turned off and reset.")

    def _build_output_section(self):
        section = theme.Section(self.root, "Playback & export")
        section.pack(side="bottom", fill="x", padx=PAD_X)
        frame = section.body
        self.play_original_button = theme.RoundedButton(frame, "▶  Original", self.play_original)
        self.play_processed_button = theme.RoundedButton(frame, "▶  Processed", self.play_processed,
                                                         variant="primary")
        self.stop_button = theme.RoundedButton(frame, "■  Stop", recorder.stop)
        self.export_button = theme.RoundedButton(frame, "Export…", self.export)
        for i, button in enumerate((self.play_original_button, self.play_processed_button,
                                    self.stop_button)):
            button.grid(row=0, column=i, padx=(0, 8))
        frame.columnconfigure(3, weight=1)
        self.export_button.grid(row=0, column=4, sticky="e")
        if not recorder.is_available():
            for button in (self.play_original_button, self.play_processed_button, self.stop_button):
                button.state(["disabled"])

    def _update_buttons(self):
        has_audio = self.signal is not None
        self.export_button.state(["!disabled"] if has_audio else ["disabled"])
        if recorder.is_available():
            for button in (self.play_original_button, self.play_processed_button):
                button.state(["!disabled"] if has_audio else ["disabled"])

    # ---------- source ----------

    def _set_source(self, signal, sr, name):
        self.signal, self.sr, self.source_name = signal, sr, name
        self.processed = None
        self.source_info.set(f"{name}  ·  {audio_io.describe(signal, sr)}")
        self._update_buttons()

    def load_file(self):
        path = filedialog.askopenfilename(
            title="Choose an audio file",
            filetypes=[("Audio / video files", "*.wav *.flac *.ogg *.mp3 *.mp4 *.m4a"),
                       ("All files", "*.*")],
        )
        if not path:
            return
        self.status.set("Loading…")
        self.root.update_idletasks()
        try:
            signal, sr = audio_io.load_audio(path)
        except Exception as exc:
            self.status.set("Loading failed.")
            messagebox.showerror("Could not load file", str(exc))
            return
        self._set_source(signal, sr, os.path.basename(path))
        self.status.set("File loaded. Turn on the effects you want and listen to the result.")

    def record(self):
        try:
            seconds = max(1, min(30, int(self.record_seconds.get())))
            self._recording = recorder.start_recording(seconds)
        except Exception as exc:
            messagebox.showerror("Recording error", str(exc))
            return
        self.record_button.state(["disabled"])
        self._countdown(seconds)

    def _countdown(self, remaining):
        if remaining > 0:
            self.status.set(f"● Recording… {remaining} s left")
            self.root.after(1000, self._countdown, remaining - 1)
            return
        recorder.finish_recording()
        self.record_button.state(["!disabled"])
        self._set_source(self._recording, recorder.RECORD_SAMPLE_RATE, "Microphone recording")
        self.status.set("Recording finished.")

    # ---------- processing, playback, export ----------

    def _process(self):
        active = [panel.effect for panel in self.panels if panel.enabled.get()]
        self.processed = apply_chain(self.signal, self.sr, active)
        names = ", ".join(effect.name for effect in active) or "none"
        self.status.set(f"Effects applied: {names}  ·  {audio_io.describe(self.processed, self.sr)}")
        return self.processed

    def play_original(self):
        recorder.play(self.signal, self.sr)

    def play_processed(self):
        try:
            recorder.play(self._process(), self.sr)
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def export(self):
        base = os.path.splitext(self.source_name or "audio")[0].replace(" ", "_")
        file_type = tk.StringVar(value="WAV")
        path = filedialog.asksaveasfilename(
            title="Export result",
            initialfile=f"{base}_effects.wav",
            defaultextension=".wav",
            filetypes=[("WAV", "*.wav"), ("MP3", "*.mp3"), ("MP4 (audio only, AAC)", "*.mp4"),
                       ("FLAC", "*.flac"), ("OGG Vorbis", "*.ogg")],
            typevariable=file_type,
        )
        if not path:
            return
        # No extension typed: take it from the selected file type.
        if not path.lower().endswith(audio_io.SUPPORTED_EXTENSIONS):
            extensions = {"MP3": ".mp3", "FLAC": ".flac", "OGG Vorbis": ".ogg"}
            path += extensions.get(file_type.get(), ".mp4" if file_type.get().startswith("MP4") else ".wav")
        self.status.set("Exporting…")
        self.root.update_idletasks()
        try:
            path = audio_io.save_audio(path, self._process(), self.sr)
        except Exception as exc:
            self.status.set("Export failed.")
            messagebox.showerror("Could not export", str(exc))
            return
        self.status.set(f"Exported: {path}")


def run():
    root = tk.Tk()
    AudioEffectsApp(root)
    if not recorder.is_available():
        messagebox.showwarning(
            "Audio unavailable",
            recorder.unavailable_reason() + "\n\nRecording and playback are disabled; "
            "loading, processing and exporting still work.",
        )
    root.mainloop()
