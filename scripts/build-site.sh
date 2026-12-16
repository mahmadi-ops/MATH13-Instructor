#!/usr/bin/env bash
# Build the deployable site: the web book, the book PDF beside it, and that
# PDF cut into one file per section in output/web/section-pdfs.
#
# Added in Dec 2026, at the instructor's request, so that the notes can be
# downloaded whole or section by section; the same script runs in the
# Winter 2027 completed notes (M13-W27), and the skeletal books have their
# own version.  The navbar's "Book PDF" and "Section PDF" buttons (see
# assets/custom.js) point at math13-course-notes.pdf and section-pdfs/ next
# to the HTML pages, so both have to end up inside output/web before
# `pretext deploy` copies that directory to the staging area.  Unlike the
# skeletal notes, sections here do not start on a new page; the split blanks
# out the neighbouring section's part of a shared page instead.
#
# The PDF is an extra on this site.  If it cannot be built cleanly the web
# book still deploys, without the PDFs, and custom.js then shows no PDF
# buttons, since it only offers files that are there.  Posting notes never
# waits on LaTeX.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PDF="math13-course-notes.pdf"

# The web book, exactly as the workflow built it before.  A local rebuild
# keeps output/web, so drop any PDFs an earlier run left there.
pretext build --deploys
rm -rf output/web/section-pdfs output/web/pdfs.json "output/web/$PDF"

# The print target in project.ptx, unchanged: no output-filename, so
# PreTeXt names the file after main.ptx.  pretext does not keep LaTeX's
# log, but it echoes xelatex's console output, so keep that transcript: a
# LaTeX error is a line beginning with "! " there, and a finished run ends
# with "Output written on main.pdf".  A LaTeX abort can leave a truncated
# PDF behind while pretext still reports success, so both are checked.
mkdir -p output
TRANSCRIPT="output/print-build.log"
status=0
pretext build print 2>&1 | tee "$TRANSCRIPT" || status=$?
BUILT="$(find output/print -maxdepth 1 -name '*.pdf' -print -quit 2>/dev/null || true)"

if [ "$status" -ne 0 ]; then
    echo "WARNING: the print build exited with status $status; deploying the web book without PDFs." >&2
elif grep -q '^! ' "$TRANSCRIPT"; then
    echo "WARNING: LaTeX reported an error, so the PDF is probably truncated;" >&2
    echo "         deploying the web book without PDFs.  From $TRANSCRIPT:" >&2
    grep -n -A3 '^! ' "$TRANSCRIPT" | head -40 >&2
elif ! grep -q '^Output written on main.pdf' "$TRANSCRIPT"; then
    echo "WARNING: xelatex never reported 'Output written on main.pdf';" >&2
    echo "         deploying the web book without PDFs." >&2
elif [ -z "$BUILT" ]; then
    echo "WARNING: no PDF in output/print; deploying the web book without PDFs." >&2
else
    cp "$BUILT" "output/web/$PDF"
    # One PDF per section, and pdfs.json, which custom.js reads to put the
    # "Book PDF" and "Section PDF" buttons in the navbar (the buttons of the
    # MATH 53 notes).  This never fails the build either: a section it cannot
    # cut simply gets no button, and if the script itself fails, pdfs.json
    # still lists the book PDF.
    python3 scripts/split_section_pdfs.py "output/web/$PDF" output/web \
        --title "MATH 13 Course Notes" --skip sec-exercises- || {
        echo "WARNING: scripts/split_section_pdfs.py failed; no section PDFs this time" >&2
        printf '{"book": {"pdf": "%s", "title": "%s"}, "sections": {}}\n' \
            "$PDF" "MATH 13 Course Notes" > output/web/pdfs.json
    }
    echo "Site ready in output/web (PDF: $(du -h "output/web/$PDF" | cut -f1))"
fi
