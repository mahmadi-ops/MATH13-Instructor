#!/usr/bin/env python3
"""Cut a book PDF into one PDF per section, and list them for the navbar.

Usage:  scripts/split_section_pdfs.py BOOK_PDF WEB_DIR --title TITLE
                                       [--new-pages] [--skip ID_PREFIX ...]

scripts/build-site.sh runs this once the web book and the book PDF are built.
BOOK_PDF is the book's PDF, already copied into WEB_DIR, the web book's
output directory.  It writes

    WEB_DIR/section-pdfs/<section id>.pdf   one file per section of the PDF
    WEB_DIR/pdfs.json                       the book PDF, and page name ->
                                            its section's PDF

    { "book": {"pdf", "title", "pages"},
      "sections": { page name: {"pdf", "number", "title", "pages"} } }

and assets/custom.js reads pdfs.json to put a "Book PDF" button in the
navbar of every page and a "Section PDF" button on a section's pages.
pdfs.json is written even when no section could be cut, so that the book
button is there whenever the book PDF is.

PreTeXt cannot build a PDF of a single section, so the files are cut from
the book PDF, at the pages where each section starts and ends.  There are
two kinds of book:

* With --new-pages the print target starts every section on a new page
  (the latex.preamble.late hook in project.ptx), as in the skeletal notes,
  so a section is simply the pages from its first to the one before the
  next section or chapter.
* Otherwise sections run on from one another, as in the completed notes,
  so a section usually shares its first page with the end of the section
  before it, and its last page with the start of the next.  On those shared
  pages the other section's part is blanked out: its text is removed and
  the area painted white, leaving the running head, the page number and
  this section's own part.  Where a section starts on its page is found
  from its typeset heading, the section number at the start of a line in
  heading type.

Either way the first section of a chapter keeps the chapter's heading and
introduction above it, and numbering and page numbers stay those of the book.

The PDF's bookmarks say on which page each section starts but carry no ids,
and the web book's table of contents carries the ids but no page numbers.
Both list the chapters and, under each, its sections in book order (the web
contents also list each chapter's introduction, which has no bookmark, so it
is left out), so the two are matched chapter by chapter: chapters by title,
their sections by position.  Anything that does not line up is skipped, or
left unmasked, with a warning in the build log rather than guessed at.
Divisions whose id begins with an ID_PREFIX given to --skip get no file (a
chapter's id skips the whole chapter, quietly: use it for a chapter that is
on the web but left out of the PDF).

The script never fails the build: if anything goes wrong it says so and
leaves the sections it could not cut without a PDF, and custom.js then shows
no section button on their pages.

Copied (December 2026) from the MATH 53 notes (mahmadi-ops/MATH-53), which
adapted it from the MATH 13 Winter 2027 notes; the same file serves every
MATH 13 and MATH 14 book, skeletal and completed, so keep the copies alike.
"""

import argparse
import json
import os
import re
import shutil
from html.parser import HTMLParser

try:
    import pymupdf
except ImportError:
    try:  # the module was called fitz before pymupdf 1.24.3
        import fitz as pymupdf
    except ImportError:  # pretext depends on it, but never fail the build
        pymupdf = None

OUT_DIR = "section-pdfs"
MAP_NAME = "pdfs.json"

HEADING_MIN = 11.5   # section headings are set larger than any body text
HEAD_ZONE = 50       # running head: lines starting this close to the top
FOOT_ZONE = 50       # running foot: lines starting this close to the bottom
AT_TOP = 25          # a heading this close below the running head starts its page
PAD = 4              # gap left above a heading when the area above is blanked

# Entries of a chapter's web contents that are not divisions of the PDF outline.
NOT_IN_OUTLINE = {"introduction", "conclusion"}


class TocParser(HTMLParser):
    """Read the nested table of contents that every page of the web book carries.

    Produces a tree of nodes {kind, href, number, title, children}, where kind
    is the PreTeXt class without its toc- prefix (chapter, section,
    subsection, introduction, ...).
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {"kind": "root", "children": []}
        self.stack = [self.root]
        self.in_toc = False
        self.toc_depth = 0
        self.capture = None  # "number" or "title" while inside those spans
        self.span_depth = 0
        self.done = False

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if not self.in_toc:
            if tag == "nav" and attrs.get("id") == "ptx-toc":
                self.in_toc = True
                self.toc_depth = 1
            return
        if tag == "nav":
            self.toc_depth += 1
        if tag == "li" and "toc-item" in classes:
            kind = next((c[4:] for c in classes if c.startswith("toc-") and c != "toc-item"), "")
            node = {"kind": kind, "href": None, "number": "", "title": "", "children": []}
            self.stack[-1]["children"].append(node)
            self.stack.append(node)
        elif tag == "a" and len(self.stack) > 1 and self.stack[-1]["href"] is None:
            self.stack[-1]["href"] = attrs.get("href")
        elif tag == "span" and len(self.stack) > 1:
            if self.capture:
                self.span_depth += 1
            elif "codenumber" in classes and not self.stack[-1]["number"]:
                self.capture, self.span_depth = "number", 1
            elif "title" in classes and not self.stack[-1]["title"]:
                self.capture, self.span_depth = "title", 1

    def handle_endtag(self, tag):
        if self.done or not self.in_toc:
            return
        if tag == "span" and self.capture:
            self.span_depth -= 1
            if self.span_depth == 0:
                self.capture = None
        elif tag == "li" and len(self.stack) > 1:
            self.stack.pop()
        elif tag == "nav":
            self.toc_depth -= 1
            if self.toc_depth == 0:
                self.done = True

    def handle_data(self, data):
        if self.capture and len(self.stack) > 1:
            self.stack[-1][self.capture] += data


def find_toc(web_dir):
    """Return the table-of-contents tree, read from the first page that has one."""
    for name in sorted(n for n in os.listdir(web_dir) if n.endswith(".html")):
        with open(os.path.join(web_dir, name), encoding="utf8") as f:
            html = f.read()
        if 'id="ptx-toc"' not in html:
            continue
        parser = TocParser()
        parser.feed(html)
        if parser.root["children"]:
            return parser.root
    return None


def chapters_of(node):
    """All chapter nodes of the tree, in book order."""
    found = []
    for child in node["children"]:
        if child["kind"] == "chapter":
            found.append(child)
        else:
            found.extend(chapters_of(child))
    return found


def pages_of(node):
    """The page names of a node and of everything chunked below it."""
    names = [node["href"].split("#")[0]] if node["href"] else []
    for child in node["children"]:
        names.extend(pages_of(child))
    return names


def plain(title):
    """A title as plain text: MathJax delimiters and backslashes dropped."""
    title = title.replace("\\(", "").replace("\\)", "")
    title = re.sub(r"\\([A-Za-z]+)", r"\1", title)
    return re.sub(r"\s+", " ", title).strip()


def key(title):
    """Letters and digits only, for matching a web title to a PDF bookmark."""
    return re.sub(r"[^0-9a-z]", "", plain(title).lower())


def lines(page):
    """(bbox, text, largest type size) of every text line on a page."""
    out = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            text = "".join(s["text"] for s in spans).strip()
            if text:
                out.append((pymupdf.Rect(line["bbox"]), text, max(s["size"] for s in spans)))
    return out


def heading_top(page, number):
    """Top of the typeset heading of section `number` on a page, or None."""
    if not number:
        return None
    pattern = re.compile(re.escape(number) + r"(\s|$)")
    tops = [r.y0 for r, text, size in lines(page) if size >= HEADING_MIN and pattern.match(text)]
    return min(tops) if tops else None


def body_limits(page):
    """Top and bottom of the area between the running head and foot."""
    height = page.rect.height
    found = lines(page)
    head = [r.y1 for r, _, _ in found if r.y0 < HEAD_ZONE]
    foot = [r.y0 for r, _, _ in found if r.y0 > height - FOOT_ZONE]
    top = max(head) + 2 if head else HEAD_ZONE - 10
    bottom = min(foot) - 2 if foot else height
    return top, bottom


def blank(page, rect):
    """Remove the text in `rect` and paint the area white, links included."""
    rect = rect & page.rect
    if rect.is_empty or rect.height < 1:
        return
    for link in page.get_links():
        if pymupdf.Rect(link["from"]).intersects(rect):
            page.delete_link(link)
    page.add_redact_annot(rect, fill=(1, 1, 1))
    try:  # keep pictures and drawings: the white paint covers them
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                              graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    except (TypeError, AttributeError):  # older PyMuPDF leaves drawings alone anyway
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
    page.draw_rect(rect, color=None, fill=(1, 1, 1), overlay=True)


def split(book, web_dir, book_name, mapping, new_pages=False, skip=()):
    """Write one PDF per section into WEB_DIR/section-pdfs; fill `mapping`."""
    out_dir = os.path.join(web_dir, OUT_DIR)
    os.makedirs(out_dir)

    toc = find_toc(web_dir)
    outline = book.get_toc(simple=True)  # [level, title, page (1-based)]

    if toc is None:
        print("split_section_pdfs: no table of contents found in", web_dir)
        chapters = []
    else:
        chapters = chapters_of(toc)

    def skipped(href):
        return bool(skip) and (href or "").split("#")[0].startswith(tuple(skip))

    # Positions of the PDF's chapter-level bookmarks, matched to the web
    # chapters by title, in order (front matter and the like are skipped).
    level1 = [i for i, entry in enumerate(outline) if entry[0] == 1]
    cursor = 0
    written = 0
    for chapter in chapters:
        if skipped(chapter["href"]):
            continue
        want = key(chapter["title"])
        pos = next((j for j in range(cursor, len(level1)) if key(outline[level1[j]][1]) == want), None)
        if pos is None:
            print(f"split_section_pdfs: WARNING no bookmark for chapter {plain(chapter['title'])!r}; skipped")
            continue
        cursor = pos + 1
        c_index = level1[pos]
        c_end = level1[pos + 1] if pos + 1 < len(level1) else len(outline)
        kids_pdf = [i for i in range(c_index + 1, c_end) if outline[i][0] == 2]
        kids_web = [k for k in chapter["children"] if k["kind"] not in NOT_IN_OUTLINE]
        if len(kids_pdf) != len(kids_web):
            print(
                f"split_section_pdfs: WARNING chapter {plain(chapter['title'])!r} has "
                f"{len(kids_web)} divisions on the web but {len(kids_pdf)} in the PDF; skipped"
            )
            continue

        for n, (i, node) in enumerate(zip(kids_pdf, kids_web)):
            href = (node["href"] or "").split("#")[0]
            if node["kind"] != "section" or not href.endswith(".html") or skipped(href):
                continue
            if key(outline[i][1]) and key(outline[i][1])[:6] != key(node["title"])[:6]:
                # Math typesets differently in the two outlines, so only the
                # opening letters are compared; they always agree when the
                # two lists line up.
                print(
                    f"split_section_pdfs: WARNING {href} is {plain(node['title'])!r} on the web "
                    f"but {outline[i][1]!r} in the PDF; skipped"
                )
                continue
            number = node["number"].strip()

            # First page, and how much of it belongs to the section before.
            cut_above = None
            if n == 0:
                start = outline[c_index][2]  # keep the chapter heading
            else:
                start = outline[i][2]
                if not new_pages:
                    page = book[start - 1]
                    top = heading_top(page, number)
                    if top is None:
                        print(f"split_section_pdfs: note: heading of {number} not found on page {start}; "
                              "its first page is left whole")
                    elif top - body_limits(page)[0] > AT_TOP:
                        cut_above = top - PAD

            # Last page, and how much of it belongs to the section after.
            cut_below = None
            nxt = next((j for j in range(i + 1, len(outline)) if outline[j][0] <= 2), None)
            if nxt is None:
                end = book.page_count
            elif outline[nxt][0] == 1 or new_pages:  # it starts a new page
                end = outline[nxt][2] - 1
            else:
                end = outline[nxt][2]
                follower = kids_web[n + 1]["number"].strip() if n + 1 < len(kids_web) else ""
                page = book[end - 1]
                top = heading_top(page, follower)
                if top is None:
                    print(f"split_section_pdfs: note: heading of {follower or 'the next division'} "
                          f"not found on page {end}; the last page of {number} is left whole")
                elif top - body_limits(page)[0] > AT_TOP:
                    cut_below = top - PAD
                else:
                    end -= 1  # the next section starts its page
            if start < 1 or end < start:
                print(f"split_section_pdfs: WARNING no page range for {href} ({start}-{end}); skipped")
                continue

            ident = href[: -len(".html")]
            label = f"{number} {plain(node['title'])}".strip()
            part = pymupdf.open()
            part.insert_pdf(book, from_page=start - 1, to_page=end - 1)
            if cut_above is not None:
                first = part[0]
                first_top = body_limits(first)[0]
                blank(first, pymupdf.Rect(0, first_top, first.rect.width, cut_above))
            if cut_below is not None:
                last = part[-1]
                blank(last, pymupdf.Rect(0, cut_below, last.rect.width, body_limits(last)[1]))

            # Bookmarks: the section and everything below it, one level up.
            stop = nxt if nxt is not None else len(outline)
            sub = [[1, label, outline[i][2] - start + 1]]
            sub += [
                [lvl - 1, title, page - start + 1]
                for lvl, title, page in outline[i + 1 : stop]
                if lvl >= 3 and start <= page <= end
            ]
            try:
                part.set_toc(sub)
            except Exception as err:  # a malformed outline only costs the bookmarks
                print(f"split_section_pdfs: note: no bookmarks for {href}: {err}")
            meta = {k: v for k, v in (book.metadata or {}).items()
                    if k in ("author", "subject", "keywords", "creator", "producer") and v}
            meta["title"] = f"{label} ({book_name})"
            part.set_metadata(meta)

            name = ident + ".pdf"
            part.save(os.path.join(out_dir, name), garbage=3, deflate=True)
            part.close()
            written += 1

            entry = {"pdf": f"{OUT_DIR}/{name}", "number": number,
                     "title": plain(node["title"]), "pages": end - start + 1}
            for page_name in pages_of(node):
                mapping.setdefault(page_name, entry)
            shared = " ".join(s for s, c in (("top", cut_above), ("bottom", cut_below)) if c is not None)
            print(f"split_section_pdfs: {name}: pages {start}-{end}"
                  + (f", blanked the other section's part at the {shared}" if shared else ""))

    print(f"split_section_pdfs: {written} section PDFs in {out_dir}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("book_pdf", help="the book PDF, already inside WEB_DIR")
    parser.add_argument("web_dir", help="the web build the PDF belongs to")
    parser.add_argument("--title", required=True,
                        help="the book's name, for the section PDFs' titles and the button")
    parser.add_argument("--new-pages", action="store_true",
                        help="the print target starts every section on a new page")
    parser.add_argument("--skip", action="append", default=[], metavar="ID_PREFIX",
                        help="give no file to divisions whose id begins with this (repeatable)")
    args = parser.parse_args()

    out_dir = os.path.join(args.web_dir, OUT_DIR)
    shutil.rmtree(out_dir, ignore_errors=True)
    mapping = {}
    book_entry = {"pdf": os.path.relpath(args.book_pdf, args.web_dir).replace(os.sep, "/"),
                  "title": args.title}
    try:
        if pymupdf is None:
            raise RuntimeError("PyMuPDF is not installed")
        book = pymupdf.open(args.book_pdf)
        book_entry["pages"] = book.page_count
        split(book, args.web_dir, args.title, mapping, args.new_pages, args.skip)
    except Exception as err:  # never take the deploy down with it
        print(f"split_section_pdfs: WARNING could not cut the section PDFs: {err!r}")

    with open(os.path.join(args.web_dir, MAP_NAME), "w", encoding="utf8") as f:
        json.dump({"book": book_entry, "sections": mapping}, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
