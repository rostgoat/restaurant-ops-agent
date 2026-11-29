"""
Turns the documents under data/sources into the markdown the policy chunker
reads: an H1 with the document's name, then one H2 per section written as
"## <number> <title>". Output goes to data/corpus, one file per document.

    api/.venv/bin/python data/convert.py
"""

from __future__ import annotations

import html
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "sources"
OUT = ROOT / "corpus"
LONG_SECTION_WORDS = 900


@dataclass
class Section:
    number: str
    title: str
    body: str


def tidy(text: str) -> str:
    text = html.unescape(text).replace("\xa0", " ").replace("​", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)

    return re.sub(r"\n{3,}", "\n\n", text).strip()


def words(text: str) -> int:
    return len(text.split())


def split_long(section: Section) -> list[Section]:
    """A section over the word limit splits at its lettered paragraphs when they
    run (a), (b), (c) in order, otherwise into numbered parts of even length."""

    if words(section.body) <= LONG_SECTION_WORDS:
        return [section]
    parts = re.split(r"\n(?=\(([a-z])\) )", section.body)
    letters = parts[1::2]

    if len(letters) >= 2 and letters == [chr(ord("a") + i) for i in range(len(letters))]:
        out = [Section(section.number, section.title, parts[0])] if parts[0].strip() else []

        for letter, body in zip(letters, parts[2::2], strict=True):
            out.append(Section(f"{section.number}({letter})", f"{section.title} ({letter})", body))

        return out
    lines = section.body.splitlines()
    chunks: list[list[str]] = [[]]

    for line in lines:
        if words("\n".join(chunks[-1])) >= LONG_SECTION_WORDS:
            chunks.append([])
        chunks[-1].append(line)

    return [
        Section(f"{section.number}/{i}", f"{section.title} (part {i})", "\n".join(c))
        for i, c in enumerate(chunks, 1)
    ]


def merged(sections: list[Section]) -> list[Section]:
    """A number that appears twice keeps the longer body: a chapter's contents
    page lists its sections before the text does."""
    by_number: dict[str, Section] = {}

    for s in sections:
        kept = by_number.get(s.number)

        if kept is None or words(s.body) > words(kept.body):
            by_number[s.number] = s

    return list(by_number.values())


def write(slug: str, title: str, sections: list[Section]) -> None:
    sections = [s for sec in merged(sections) for s in split_long(sec) if s.body.strip()]
    lines = [f"# {title}", ""]

    for s in sections:
        lines += [f"## {s.number} {s.title}", "", s.body.strip(), ""]
    (OUT / f"{slug}.md").write_text("\n".join(lines))
    print(f"{slug}: {len(sections)} sections, {sum(words(s.body) for s in sections)} words")


# ------------------------------------------------------------ CFR XML


def title_case(upper: str) -> str:
    small = {"and", "of", "the", "for", "to", "in", "on", "or", "a", "an"}
    out = []

    for i, w in enumerate(upper.lower().split()):
        out.append(w if w in small and i > 0 else w.capitalize())

    return " ".join(out)


SINGLE_SECTION_TITLES = {
    "64.1200": "47 CFR Part 64, Restrictions on Telemarketing and Telephone Solicitation",
}


def cfr(path: Path, title_number: int) -> None:
    root = ET.parse(path).getroot()
    sections = []

    for sec in root.iter("SECTION"):
        number = (sec.findtext("SECTNO") or "").replace("§", "").strip()
        subject = (sec.findtext("SUBJECT") or "").strip().rstrip(".")
        paragraphs = [
            tidy("".join(child.itertext()))
            for child in sec
            if child.tag not in ("SECTNO", "SUBJECT", "CITA")
        ]
        sections.append(Section(number, subject, "\n".join(p for p in paragraphs if p)))
    part = root.find(".//PART")
    heading = part.findtext("HD") if part is not None else ""
    m = re.match(r"PART (\d+)\W+(.+)", heading or "")

    # A single-section granule repeats the section once per pending amendment;
    # the longest copy is the one in force.
    if part is None and sections:
        only = max(sections, key=lambda s: words(s.body))
        write(path.stem, SINGLE_SECTION_TITLES[only.number], [only])
    elif m:
        write(path.stem, f"{title_number} CFR Part {m.group(1)}, {title_case(m.group(2))}", sections)


# ------------------------------------------------------------ HTML


class Text(HTMLParser):
    """Page text with a line break at every block or inline-heading tag."""

    BREAK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "strong", "b", "ol", "ul"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style", "nav", "footer", "header"):
            self.skip += 1

        if tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "footer", "header"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def page_lines(path: Path) -> list[str]:
    parser = Text()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))

    return [line.strip() for line in tidy("".join(parser.parts)).splitlines() if line.strip()]


def numbered(lines: list[str], heading: re.Pattern[str]) -> list[Section]:
    """Sections start at lines matching the heading pattern: number, title, rest."""
    sections: list[Section] = []

    for line in lines:
        m = heading.match(line)

        if m:
            rest = (m.group(3) or "").strip() if m.lastindex and m.lastindex >= 3 else ""
            sections.append(Section(m.group(1), m.group(2).strip().rstrip("."), rest))
        elif sections:
            sections[-1].body += "\n" + line

    return sections


UPPER_HEADING = re.compile(r"^(\d{1,2})\.\s+([A-Z][A-Z0-9 ,&/'’()-]{2,80})\.?(\s+.*)?$")
TITLE_HEADING = re.compile(r"^(\d{1,2})\.\s+([A-Z][^.\n]{2,80}?)\.(\s+.*)?$")
BARE_HEADING = re.compile(r"^(\d{1,2})\.\s+([A-Z][^.\n]{2,80}?)\s*$")


def terms(path: Path, title: str, heading: re.Pattern[str]) -> None:
    write(path.stem, title, numbered(page_lines(path), heading))


class ListSections(HTMLParser):
    """The top-level items of the page's ordered lists, each a section whose
    title is its first bold run."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.sections: list[Section] = []
        self.bold = 0
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style", "nav", "footer", "header"):
            self.skip += 1

        if tag == "ol":
            self.depth += 1
        elif tag == "li" and self.depth == 1 and not self.skip:
            self.sections.append(Section(str(len(self.sections) + 1), "", ""))
        elif tag in ("b", "strong"):
            self.bold += 1
        elif tag in ("p", "li", "br", "div") and self.sections:
            self.sections[-1].body += "\n"

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "footer", "header"):
            self.skip = max(0, self.skip - 1)

        if tag == "ol":
            self.depth -= 1
        elif tag in ("b", "strong"):
            self.bold = max(0, self.bold - 1)

    def handle_data(self, data: str) -> None:
        if not self.sections or self.skip or self.depth < 1:
            return
        current = self.sections[-1]

        if self.bold and not current.title and data.strip():
            current.title = data.strip().rstrip(".:")
        else:
            current.body += data


def list_terms(path: Path, title: str) -> None:
    parser = ListSections()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    sections = [
        Section(s.number, s.title or f"Section {s.number}", tidy(s.body))
        for s in parser.sections
        if words(s.body) > 20
    ]

    for i, s in enumerate(sections, 1):
        s.number = str(i)
    write(path.stem, title, sections)


ILGA_HEADING = re.compile(r"^SECTION\s+(210\.\d+)\s+(.+)$")


def illinois(folder: Path) -> None:
    sections = []

    for path in sorted(folder.glob("*.html"), key=lambda p: float(p.stem.split(".", 1)[1])):
        lines = page_lines(path)
        start = next((i for i, l in enumerate(lines) if ILGA_HEADING.match(l)), None)

        if start is None:
            print(f"  no heading in {path.name}", file=sys.stderr)
            continue
        m = ILGA_HEADING.match(lines[start])
        body = []

        for line in lines[start + 1 :]:
            if line.startswith("(Source:"):
                break

            if not re.match(r"^Section\s+210\.\d+", line):
                body.append(line)
        sections.append(Section(m.group(1), title_case(m.group(2)), "\n".join(body)))
    write("il-admin-code-56-210", "56 Ill. Adm. Code Part 210, Minimum Wage Law", sections)


# ------------------------------------------------------------ PDF


def pdf_lines(path: Path, first: int, last: int | None, drop: list[re.Pattern[str]]) -> list[str]:
    reader = pypdf.PdfReader(path)
    lines: list[str] = []

    for page in reader.pages[first:last]:
        for line in (page.extract_text() or "").splitlines():
            line = line.strip()

            if line and not any(d.match(line) for d in drop):
                lines.append(line)

    return lines


FOOD_CODE_HEADING = re.compile(r"^(\d-\d{3}\.\d{2})\s+(.+?)\.?\s*$")
FOOD_CODE_DROP = [re.compile(r"^FDA Food Code 2022\b"), re.compile(r"^Chapter \d+ - \d+$")]


def food_code() -> None:
    reader = pypdf.PdfReader(SOURCES / "public" / "fda-food-code-2022.pdf")
    texts = [p.extract_text() or "" for p in reader.pages]
    first = next(i for i, t in enumerate(texts) if re.search(r"^1-101\.10\b", t, re.M))
    last = next(i for i, t in enumerate(texts) if i > first and re.search(r"^\s*Annex 1\b", t, re.M))
    lines = pdf_lines(SOURCES / "public" / "fda-food-code-2022.pdf", first, last, FOOD_CODE_DROP)
    write("fda-food-code-2022", "FDA Food Code 2022", numbered(lines, FOOD_CODE_HEADING))


CTIA_HEADING = re.compile(r"^(\d(?:\.\d)?)\s+([A-Z][A-Za-z ,/()&-]{2,70})$")
CTIA_DROP = [re.compile(r"^Messaging Principles and Best Practices"), re.compile(r"^Page \d+ of \d+$")]


def ctia() -> None:
    path = SOURCES / "restricted" / "ctia-messaging-principles.pdf"
    lines = pdf_lines(path, 3, None, CTIA_DROP)
    write(path.stem, "CTIA Messaging Principles and Best Practices (2023)", numbered(lines, CTIA_HEADING))


COMPS_HEADING = re.compile(r"^(?:Rule )?(\d(?:\.\d{1,2})?)\.?\s+([A-Z][A-Za-z ,&/()-]{2,60})\.?\s*$")
COMPS_DROP = [re.compile(r"^Division of Labor Standards and Statistics"), re.compile(r"^\d{1,2}$")]


def comps() -> None:
    path = SOURCES / "public" / "co-comps-order-39.pdf"
    lines = pdf_lines(path, 0, None, COMPS_DROP)
    sections = [s for s in numbered(lines, COMPS_HEADING) if words(s.body) > 15]
    write(path.stem, "Colorado COMPS Order #39 (7 CCR 1103-1)", sections)


# ------------------------------------------------------------ main


def main() -> None:
    OUT.mkdir(exist_ok=True)
    public = SOURCES / "public"
    restricted = SOURCES / "restricted"

    for name, title_number in [
        ("cfr-21-part117-food-safety-preventive-controls", 21),
        ("cfr-29-part531-tips-wage-payments", 29),
        ("cfr-29-part570-child-labor", 29),
        ("cfr-29-part778-overtime", 29),
        ("cfr-29-part785-hours-worked", 29),
        ("cfr-47-sec64.1200-text-and-call-consent", 47),
    ]:
        cfr(public / f"{name}.xml", title_number)
    illinois(public / "il-admin-code-56-210")
    comps()
    food_code()
    ctia()
    terms(restricted / "doordash-merchant-terms-s1-11.html", "DoorDash Merchant Terms of Service", UPPER_HEADING)
    terms(restricted / "doordash-merchant-terms-s12-25.html", "DoorDash Merchant Terms of Service (Sections 12 to 25)", UPPER_HEADING)
    terms(restricted / "doordash-drive-addendum.html", "DoorDash Drive Addendum", UPPER_HEADING)
    terms(restricted / "doordash-self-delivery-addendum.html", "DoorDash Self-Delivery Addendum", UPPER_HEADING)
    list_terms(restricted / "doordash-storefront-terms.html", "DoorDash Storefront Merchant Terms")
    terms(restricted / "uber-eats-merchant-terms.html", "Uber Eats Merchant Terms and Conditions", TITLE_HEADING)
    list_terms(restricted / "grubhub-restaurant-terms.html", "Grubhub Merchant Terms")
    terms(restricted / "square-general-terms.html", "Square General Terms of Service", BARE_HEADING)
    terms(restricted / "square-payment-terms.html", "Square Payment Terms", BARE_HEADING)


if __name__ == "__main__":
    main()
