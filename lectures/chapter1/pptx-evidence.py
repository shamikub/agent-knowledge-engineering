"""Inventory native PPTX evidence with slide and shape references."""
import argparse
import hashlib
import json
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def inventory(shapes, parent=()):
    for shape in shapes:
        path = (*parent, shape.shape_id)
        item = {
            "shape_path": path,
            "name": shape.name,
            "kind": str(shape.shape_type),
            "local_bbox_emu": [shape.left, shape.top, shape.width, shape.height],
            "rotation_deg": shape.rotation,
        }
        if shape.has_text_frame:
            item["paragraphs"] = [
                {"text": p.text, "level": p.level} for p in shape.text_frame.paragraphs
            ]
        if shape.has_table:
            item["cells"] = [
                {"row": r, "col": c, "text": cell.text,
                 "row_span": cell.span_height, "col_span": cell.span_width}
                for r, row in enumerate(shape.table.rows)
                for c, cell in enumerate(row.cells)
                if not cell.is_spanned
            ]
        if shape.has_chart:
            item["chart_part"] = str(shape.chart.part.partname)
        yield item
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from inventory(shape.shapes, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    args = parser.parse_args()
    deck = Presentation(args.pptx)
    slides = []
    for number, slide in enumerate(deck.slides, 1):
        notes = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        slides.append({
            "number": number,
            "part": str(slide.part.partname),
            "hidden": slide.element.get("show") in {"0", "false"},
            "notes": notes.text if notes is not None else None,
            "shapes": list(inventory(slide.shapes)),
        })
    print(json.dumps({
        "sha256": hashlib.sha256(args.pptx.read_bytes()).hexdigest(),
        "slide_size_emu": [deck.slide_width, deck.slide_height],
        "slides": slides,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
