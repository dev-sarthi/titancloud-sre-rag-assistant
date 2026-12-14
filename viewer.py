"""Local desktop assessment viewer. Run with --capture to save the actual window."""
import sys
import tkinter as tk
from config import ROOT, MODEL
from evaluate import evaluate
from ingest import index


def main():
    idx = index()
    rows = list(evaluate())
    window = tk.Tk()
    window.title("TitanCloud | Runbook evaluation")
    window.configure(bg="#eaf0f6")
    width = min(1060, window.winfo_screenwidth() - 80)

    def label(parent, text, color, size=10, bold=False):
        widget = tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                          justify="left", wraplength=width-62,
                          font=("Segoe UI", size, "bold" if bold else "normal"))
        widget.pack(fill="x", padx=16)

    header = tk.Frame(window, bg="#102940", pady=8)
    header.pack(fill="x")
    label(header, "TitanCloud   /   Incident runbook evaluation", "white", 15, True)
    label(header, f"ChromaDB    |    {idx.pages} pages    |    {idx.db.count()} chunks    |    "
          f"{MODEL}    |    {sum(r['status']=='PASS' for r in rows)} of {len(rows)} passed",
          "#8be1d4")
    for i, row in enumerate(rows, 1):
        panel = tk.Frame(window, bg="white", pady=5)
        panel.pack(fill="x", padx=6, pady=3)
        source = "   /   PDF p. " + str(row["sources"][0]) if row["sources"] else ""
        label(panel, f"Q{i}    {row['status']}{source}", "#067768" if row["status"] == "PASS"
              else "#b42924", 9, True)
        label(panel, row["question"], "#172d48", 10, True)
        label(panel, row["answer"], "#344962")
    window.geometry("+25+25")
    if "--capture" in sys.argv:
        def capture():
            from PIL import ImageGrab
            folder = ROOT / "screenshots"
            folder.mkdir(exist_ok=True)
            x, y = window.winfo_rootx(), window.winfo_rooty()
            w, h = window.winfo_width(), window.winfo_height()
            print(w, h, flush=True)
            window.after(500, window.destroy)
            ImageGrab.grab(window=window.winfo_id()).save(folder / "execution_output.png")
            window.destroy()
        window.after(1400, capture)
    window.mainloop()


if __name__ == "__main__":
    main()

