import argparse
import hashlib
import json
import tkinter as tk
from pathlib import Path
from tempfile import NamedTemporaryFile
from tkinter import messagebox, ttk

import pymupdf

KEYS = ("x0", "y0", "x1", "y1")


def box(start, end, width, height, zoom):
    x, y = start
    u, v = end
    left, right = sorted(max(0, min(width, n / zoom)) for n in (x, u))
    top, bottom = sorted(max(0, min(height, n / zoom)) for n in (y, v))
    if right - left < 1 or bottom - top < 1:
        return None
    return dict(zip(KEYS, (left, top, right, bottom), strict=True))


def save_copy(path, original, data):
    if path.read_bytes() != original:
        raise ValueError("File changed outside this window. Reopen before editing.")
    payload = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    with NamedTemporaryFile(dir=path.parent, prefix=path.stem + ".", suffix=".bak",
                            delete=False) as backup:
        backup.write(original)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(payload)
    Path(temp.name).replace(path)
    return payload, Path(backup.name)


def main():
    from researchgraph.evaluation.extraction.models import PageAnnotation
    from researchgraph.ingestion.collector import load_metadata

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation", type=Path)
    args = parser.parse_args()
    path = args.annotation
    original = path.read_bytes()
    annotation = PageAnnotation.model_validate_json(original)
    data = json.loads(original)
    records = load_metadata(Path("data/raw/curated_metadata.jsonl"))
    paper = next((p for p in records if p.versioned_id == annotation.versioned_id), None)
    if not paper or not paper.local_pdf_path or paper.paper_id != annotation.paper_id:
        raise SystemExit("Matching PDF missing from curated metadata.")
    pdf = Path(paper.local_pdf_path)
    with pdf.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != annotation.file_hash or digest != paper.file_hash:
        raise SystemExit("PDF hash mismatch. Check the annotation and metadata.")
    zoom = 2
    with pymupdf.open(pdf) as doc:
        page = doc[annotation.page_number - 1]
        if page.rotation:
            raise SystemExit("Rotated pages are unsupported in this version.")
        w, h = page.rect.width, page.rect.height
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False,
                              colorspace=pymupdf.csRGB)
    root = tk.Tk()
    root.title(f"ResearchGraph  |  {annotation.versioned_id}  •  Page {annotation.page_number}")
    root.geometry(f"{min(1550, root.winfo_screenwidth()-60)}x"
                  f"{min(950, root.winfo_screenheight()-100)}")
    side = ttk.Frame(root, padding=12)
    side.pack(side="left", fill="y")
    view = ttk.Frame(root)
    view.pack(fill="both", expand=True)
    view.rowconfigure(0, weight=1)
    view.columnconfigure(0, weight=1)
    canvas = tk.Canvas(view, bg="#e8eef5", cursor="crosshair", highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="nsew")
    vs = ttk.Scrollbar(view, command=canvas.yview)
    hs = ttk.Scrollbar(view, orient="horizontal", command=canvas.xview)
    vs.grid(row=0, column=1, sticky="ns")
    hs.grid(row=1, column=0, sticky="ew")
    canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set,
                     scrollregion=(0, 0, pix.width, pix.height))
    image = tk.PhotoImage(data=pix.tobytes("ppm"), format="PPM")
    canvas.create_image(0, 0, image=image, anchor="nw")
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-int(e.delta/120), "units"))
    items = sorted(data["elements"], key=lambda a: a["reading_order"])
    ttk.Label(side, text="Select an element, then drag on the PDF.").pack()
    listing = tk.Listbox(side, height=14, width=36, exportselection=False)
    listing.pack(fill="x", pady=8)
    for a in items:
        listing.insert("end", f"{a['reading_order']:02}   {a['element_id']}")
    listing.selection_set(0)
    details = tk.StringVar()
    status = tk.StringVar(value="Orange = selected   •   Blue = other boxes")
    history = []
    start = None

    def current():
        return items[listing.curselection()[0]]

    def refresh(event=None):
        canvas.delete("overlay")
        active = current()
        for item in items:
            b = item.get("bounding_box")
            if b:
                coords = [zoom * b[k] for k in KEYS]
                canvas.create_rectangle(*coords, outline="#e65000" if item is active
                                        else "#3174ad", width=3 if item is active else 1,
                                        tags="overlay")
        b = active.get("bounding_box")
        if event and b:
            canvas.yview_moveto(max(0, (b["y0"] - 40) / h))
            canvas.xview_moveto(max(0, (b["x0"] - 40) / w))
        label = ", ".join(f"{b[k]:.1f}" for k in KEYS) if b else "No box"
        text = active.get("latex") or active.get("text") or active["element_type"]
        details.set(label + "\n" + text[:145])

    def point(event):
        return canvas.canvasx(event.x), canvas.canvasy(event.y)

    def press(event):
        nonlocal start
        start = point(event)

    def drag(event):
        if start:
            canvas.delete("preview")
            canvas.create_rectangle(*start, *point(event), outline="#00835f",
                                    width=2, tags="preview")

    def change(value):
        item = current()
        history.append((item, item.get("bounding_box")))
        item["bounding_box"] = value
        status.set("Unsaved changes")
        refresh()

    def release(event):
        nonlocal start
        canvas.delete("preview")
        if start:
            result = box(start, point(event), w, h, zoom)
            start = None
            if result:
                change(result)

    def undo():
        if history:
            item, old = history.pop()
            item["bounding_box"] = old
            status.set("Unsaved changes" if history else "No pending changes")
            refresh()

    def save():
        nonlocal original
        if not history:
            return
        try:
            data["annotation_status"] = "draft"
            PageAnnotation.model_validate(data)
            original, backup = save_copy(path, original, data)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Save failed", str(exc))
            return
        history.clear()
        status.set("Saved as draft. Backup: " + backup.name)

    def close():
        if not history or messagebox.askyesno("Close", "Discard unsaved changes?"):
            root.destroy()

    listing.bind("<<ListboxSelect>>", refresh)
    canvas.bind("<ButtonPress-1>", press)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", release)
    for title, action in [("Undo", undo), ("Clear selected box", lambda: change(None)),
                          ("Save draft + backup", save)]:
        ttk.Button(side, text=title, command=action).pack(fill="x", pady=2)
    for var in (status, details):
        ttk.Label(side, textvariable=var, wraplength=250, justify="left").pack(pady=5)
    root.protocol("WM_DELETE_WINDOW", close)
    refresh()
    root.mainloop()


if __name__ == "__main__":
    main()
