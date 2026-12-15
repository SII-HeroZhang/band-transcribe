#!/usr/bin/env python3
"""Assemble an ordered list of finished PDFs into a linked book and a parts ZIP."""
import argparse
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pymupdf as pdf

PER_PAGE = 16
INK, TEAL, LINE = (.08, .16, .22), (0, .41, .38), (.73, .8, .82)


def add_index(book, title, rows, pages):
    font = pdf.Font("china-s")
    for n in range(pages):
        page = book[n]
        page.insert_font(fontname="Band", fontbuffer=font.buffer)

        def label(x, y, text, size, limit, color=INK):
            size = min(size, size * limit / max(1, font.text_length(text, fontsize=size)))
            if size < 8 or any(not font.has_glyph(ord(c)) for c in text):
                raise ValueError(f"Shorten the label or use supported characters: {text}")
            page.insert_text((x, y), text, fontsize=size, fontname="Band", color=color)

        label(38, 48, f"BAND PARTS    /    {n + 1:02}     ·     {pages:02}", 10, 400, TEAL)
        label(38, 98, title, 31, 516)
        page.draw_line((38, 122), (557, 122), color=TEAL, width=1.4)
        label(38, 149, "分谱目录    /    PARTS", 12, 340)
        label(490, 149, "页码", 10, 66, TEAL)
        for j, (name, first, last) in enumerate(rows[n * PER_PAGE:(n + 1) * PER_PAGE]):
            y = 184 + j * 38
            label(38, y, name, 13, 430)
            label(490, y, f"{first:02} - {last:02}", 11, 66, TEAL)
            page.draw_line((38, y + 12), (557, y + 12), color=LINE, width=.5)
            page.insert_link(dict(kind=pdf.LINK_GOTO, page=first - 1, to=pdf.Point(0, 0),
                                  **{"from": pdf.Rect(36, y - 23, 558, y + 12)}))


def assemble(title, paths, folder):
    book = pdf.open()
    pages = ceil(len(paths) / PER_PAGE)
    for _ in range(pages):
        book.new_page(width=595, height=842)
    rows, toc = [], [[1, "目录", 1]]
    with ZipFile(folder / "parts.zip", "x", ZIP_DEFLATED) as archive:
        for path in paths:
            with pdf.open(path) as part:
                if not part.is_pdf or part.needs_pass or not len(part):
                    raise ValueError(f"Expected a readable PDF: {path}")
                start = len(book)
                book.insert_pdf(part)
                rows.append((path.stem, start + 1, len(book)))
                toc.append([1, path.stem, start + 1])
                for level, text, page, dest in part.get_toc(simple=False):
                    if 1 <= page <= len(part):
                        point = dest.get("to") or pdf.Point(0, 0)
                        toc.append([level + 1, text, start + page,
                                    dict(kind=pdf.LINK_GOTO, page=start + page - 1, to=point)])
            archive.write(path, path.name)
    add_index(book, title, rows, pages)
    book.set_toc(toc, collapse=1)
    book.set_metadata({"title": title})
    book.save(folder / "book.pdf", garbage=4, deflate=True)
    book.close()
    with pdf.open(folder / "book.pdf") as check, ZipFile(folder / "parts.zip") as archive:
        links = [link["page"] + 1 for i in range(pages) for link in check[i].get_links()]
        if links != [r[1] for r in rows] or len(check) != rows[-1][2]:
            raise ValueError("Page map mismatch")
        if archive.testzip() or archive.namelist() != [p.name for p in paths]:
            raise ValueError("ZIP verification failed")
        for page in check:
            page.get_pixmap(matrix=pdf.Matrix(.5, .5), colorspace=pdf.csGRAY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    parser.add_argument("parts", type=Path, nargs="+", help="PDFs in print order")
    args = parser.parse_args()
    if not args.title.strip() or args.out.exists():
        parser.error("Supply a title and a new output directory")
    names = {p.name.casefold() for p in args.parts}
    if len(names) != len(args.parts) or any(p.suffix.lower() != ".pdf" for p in args.parts):
        parser.error("Use unique PDF filenames")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temp:
        assemble(args.title, args.parts, Path(temp))
        args.out.mkdir()
        for path in Path(temp).iterdir():
            path.rename(args.out / path.name)


if __name__ == "__main__":
    main()
