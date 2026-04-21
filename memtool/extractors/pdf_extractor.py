from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from memtool.extractors.pdf_challenger import (
    probe_marker,
    probe_pymupdf4llm,
    probe_unstructured,
)


@dataclass(slots=True)
class PdfExtractionDetails:
    text: str
    page_count: int
    extracted_pages: int
    rendered_chars: int
    diagnostic_label: str
    diagnostic_detail: str
    weak_extraction: bool
    engine: str
    render_mode: str
    path_label: str
    path_detail: str
    route_label: str
    route_detail: str


PATH_B_PAGE_COUNT_THRESHOLD = 150
PATH_C_PAGE_COUNT_THRESHOLD = 300

SCIENTIFIC_TERMS = (
    "abstract",
    "introduction",
    "method",
    "methods",
    "results",
    "discussion",
    "conclusion",
    "references",
    "bibliography",
    "doi",
    "journal",
    "et al",
)

TABLE_TERMS = (
    "table ",
    "table:",
    "figure ",
    "figure:",
    "fig. ",
    "caption",
    "appendix",
    "supplementary",
)


def _normalize_pdf_page_text(text: str) -> str:
    cleaned_lines: list[str] = []
    previous_blank = False
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        normalized_line = " ".join(raw_line.split())
        if not normalized_line:
            if not previous_blank and cleaned_lines:
                cleaned_lines.append("")
            previous_blank = True
            continue
        cleaned_lines.append(normalized_line)
        previous_blank = False
    return "\n".join(cleaned_lines).strip()


def _count_term_hits(text: str, terms: tuple[str, ...]) -> int:
    lowered = text.lower()
    return sum(1 for term in terms if term in lowered)


def _detect_repeated_edge_lines(page_texts: list[str]) -> bool:
    if len(page_texts) < 4:
        return False

    first_lines: dict[str, int] = {}
    last_lines: dict[str, int] = {}
    for page_text in page_texts:
        lines = [line.strip().lower() for line in page_text.splitlines() if line.strip()]
        if not lines:
            continue
        first_lines[lines[0]] = first_lines.get(lines[0], 0) + 1
        last_lines[lines[-1]] = last_lines.get(lines[-1], 0) + 1

    repeated_first = any(count >= 3 for count in first_lines.values())
    repeated_last = any(count >= 3 for count in last_lines.values())
    return repeated_first or repeated_last


def _build_route_hint(
    *,
    page_count: int,
    extracted_page_texts: list[str],
    weak_extraction: bool,
) -> tuple[str, str]:
    combined_text = "\n".join(extracted_page_texts)
    cues: list[str] = []

    if page_count > PATH_B_PAGE_COUNT_THRESHOLD:
        cues.append(f"page count above ordinary range ({page_count} pages)")

    scientific_hits = _count_term_hits(combined_text, SCIENTIFIC_TERMS)
    if scientific_hits >= 3:
        cues.append("scientific/reference-heavy text")

    table_hits = _count_term_hits(combined_text, TABLE_TERMS)
    if table_hits >= 2:
        cues.append("table/figure-heavy text")

    if _detect_repeated_edge_lines(extracted_page_texts):
        cues.append("repeated header/footer-like lines")

    if not cues:
        return (
            "stay on Path A",
            "page count and extracted text still fit the ordinary pypdf path",
        )

    if page_count >= PATH_C_PAGE_COUNT_THRESHOLD and weak_extraction:
        cue_summary = ", ".join(cues)
        return (
            "flag for Path C only if Path B fails",
            f"{cue_summary}; this looks large or complex enough that heavyweight fallback may be warranted only after Path B review",
        )

    cue_summary = ", ".join(cues)
    return (
        "flag for Path B review",
        f"{cue_summary}; this PDF looks more complex than the ordinary Path A baseline",
    )


def extract_pdf_path_a_details(path: Path) -> PdfExtractionDetails:
    reader = PdfReader(str(path))
    lines: list[str] = []
    extracted_pages = 0
    extracted_page_texts: list[str] = []

    for index, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        normalized = _normalize_pdf_page_text(raw_text)
        if not normalized:
            continue
        extracted_pages += 1
        extracted_page_texts.append(normalized)
        if lines:
            lines.append("")
        lines.append(f"page {index}:")
        lines.append(normalized)

    text = "\n".join(lines)
    rendered_chars = len(text)
    page_count = len(reader.pages)
    content_chars = sum(len(page_text.replace("\n", " ")) for page_text in extracted_page_texts)
    sparse_but_complete = (
        extracted_pages == page_count
        and page_count > 0
        and content_chars >= page_count * 12
    )
    enough_text = content_chars >= max(40, page_count * 20)

    if rendered_chars == 0 or extracted_pages == 0:
        route_label, route_detail = _build_route_hint(
            page_count=page_count,
            extracted_page_texts=extracted_page_texts,
            weak_extraction=True,
        )
        return PdfExtractionDetails(
            text=text,
            page_count=page_count,
            extracted_pages=extracted_pages,
            rendered_chars=rendered_chars,
            diagnostic_label="likely unsupported/harder PDF",
            diagnostic_detail="no useful text was extracted from any PDF page",
            weak_extraction=True,
            engine="pypdf",
            render_mode="ordinary text PDF pages",
            path_label="Path A",
            path_detail="ordinary PDF lane kept the document on the pypdf baseline",
            route_label=route_label,
            route_detail=route_detail,
        )

    if extracted_pages < page_count:
        route_label, route_detail = _build_route_hint(
            page_count=page_count,
            extracted_page_texts=extracted_page_texts,
            weak_extraction=True,
        )
        return PdfExtractionDetails(
            text=text,
            page_count=page_count,
            extracted_pages=extracted_pages,
            rendered_chars=rendered_chars,
            diagnostic_label="PDF extracted minimal text",
            diagnostic_detail=(
                f"extracted text from {extracted_pages} of {page_count} page(s); "
                "some PDF pages produced no useful text"
            ),
            weak_extraction=True,
            engine="pypdf",
            render_mode="ordinary text PDF pages",
            path_label="Path A",
            path_detail="ordinary PDF lane kept the document on the pypdf baseline",
            route_label=route_label,
            route_detail=route_detail,
        )

    if not enough_text and not sparse_but_complete:
        route_label, route_detail = _build_route_hint(
            page_count=page_count,
            extracted_page_texts=extracted_page_texts,
            weak_extraction=True,
        )
        return PdfExtractionDetails(
            text=text,
            page_count=page_count,
            extracted_pages=extracted_pages,
            rendered_chars=rendered_chars,
            diagnostic_label="PDF extracted minimal text",
            diagnostic_detail=(
                f"extracted text from {extracted_pages} of {page_count} page(s); "
                "overall text volume is still low"
            ),
            weak_extraction=True,
            engine="pypdf",
            render_mode="ordinary text PDF pages",
            path_label="Path A",
            path_detail="ordinary PDF lane kept the document on the pypdf baseline",
            route_label=route_label,
            route_detail=route_detail,
        )

    route_label, route_detail = _build_route_hint(
        page_count=page_count,
        extracted_page_texts=extracted_page_texts,
        weak_extraction=False,
    )
    return PdfExtractionDetails(
        text=text,
        page_count=page_count,
        extracted_pages=extracted_pages,
        rendered_chars=rendered_chars,
        diagnostic_label="ordinary PDF extracted successfully",
        diagnostic_detail=f"extracted text from {extracted_pages} of {page_count} page(s)",
        weak_extraction=False,
        engine="pypdf",
        render_mode="ordinary text PDF pages",
        path_label="Path A",
        path_detail="ordinary PDF lane kept the document on the pypdf baseline",
        route_label=route_label,
        route_detail=route_detail,
    )


def extract_pdf_details(path: Path) -> PdfExtractionDetails:
    ordinary = extract_pdf_path_a_details(path)
    if ordinary.route_label == "stay on Path A":
        return ordinary

    challenger = probe_pymupdf4llm(path)
    heavy_fallback = None
    deep_fallback = None
    if challenger.status == "available" and challenger.rendered_chars > 0:
        weak_extraction = challenger.rendered_chars < max(40, ordinary.page_count * 20)
        return PdfExtractionDetails(
            text=challenger.text,
            page_count=ordinary.page_count,
            extracted_pages=ordinary.page_count,
            rendered_chars=challenger.rendered_chars,
            diagnostic_label="complex PDF extracted through Path B",
            diagnostic_detail=(
                f"{ordinary.route_detail}; Path B used pymupdf4llm and returned "
                f"{challenger.rendered_chars} char(s) of structured text"
            ),
            weak_extraction=weak_extraction,
            engine=challenger.engine,
            render_mode=challenger.render_mode,
            path_label="Path B",
            path_detail="routing cues promoted this PDF into the structured pymupdf4llm ingest lane",
            route_label=ordinary.route_label,
            route_detail=ordinary.route_detail,
        )

    if ordinary.route_label == "flag for Path C only if Path B fails":
        heavy_fallback = probe_marker(path)
        if heavy_fallback.status == "available" and heavy_fallback.rendered_chars > 0:
            weak_extraction = heavy_fallback.rendered_chars < max(
                40, ordinary.page_count * 20
            )
            return PdfExtractionDetails(
                text=heavy_fallback.text,
                page_count=ordinary.page_count,
                extracted_pages=ordinary.page_count,
                rendered_chars=heavy_fallback.rendered_chars,
                diagnostic_label="hard PDF extracted through Path C",
                diagnostic_detail=(
                    f"{ordinary.route_detail}; Path B could not be used because "
                    f"{challenger.diagnostic_detail.lower()}; Path C used marker and "
                    f"returned {heavy_fallback.rendered_chars} char(s) of structured text"
                ),
                weak_extraction=weak_extraction,
                engine=heavy_fallback.engine,
                render_mode=heavy_fallback.render_mode,
                path_label="Path C",
                path_detail="routing cues escalated this PDF into the heavy marker fallback lane after Path B could not be used",
                route_label=ordinary.route_label,
                route_detail=ordinary.route_detail,
            )
        deep_fallback = probe_unstructured(path)
        if deep_fallback.status == "available" and deep_fallback.rendered_chars > 0:
            weak_extraction = deep_fallback.rendered_chars < max(
                40, ordinary.page_count * 20
            )
            return PdfExtractionDetails(
                text=deep_fallback.text,
                page_count=ordinary.page_count,
                extracted_pages=ordinary.page_count,
                rendered_chars=deep_fallback.rendered_chars,
                diagnostic_label="hard PDF extracted through Path D",
                diagnostic_detail=(
                    f"{ordinary.route_detail}; Path B could not be used because "
                    f"{challenger.diagnostic_detail.lower()}; Path C could not be used because "
                    f"{heavy_fallback.diagnostic_detail.lower()}; Path D used unstructured and "
                    f"returned {deep_fallback.rendered_chars} char(s) of text"
                ),
                weak_extraction=weak_extraction,
                engine=deep_fallback.engine,
                render_mode=deep_fallback.render_mode,
                path_label="Path D",
                path_detail="routing cues escalated this PDF into the unstructured fallback lane after Path B and Path C could not be used",
                route_label=ordinary.route_label,
                route_detail=ordinary.route_detail,
            )

    fallback_label = ordinary.diagnostic_label
    fallback_detail = ordinary.diagnostic_detail
    if ordinary.route_label == "flag for Path B review":
        fallback_label = "Path B unavailable; ordinary path kept"
        fallback_detail = (
            f"{ordinary.route_detail}; Path B could not be used because "
            f"{challenger.diagnostic_detail.lower()}"
        )
    elif ordinary.route_label == "flag for Path C only if Path B fails":
        if heavy_fallback is None:
            heavy_fallback = probe_marker(path)
        if deep_fallback is None:
            deep_fallback = probe_unstructured(path)
        fallback_label = "Path D unavailable; ordinary path kept"
        fallback_detail = (
            f"{ordinary.route_detail}; Path B could not be used because "
            f"{challenger.diagnostic_detail.lower()}; Path C could not be used because "
            f"{heavy_fallback.diagnostic_detail.lower()}; Path D could not be used because "
            f"{deep_fallback.diagnostic_detail.lower()}"
        )

    return PdfExtractionDetails(
        text=ordinary.text,
        page_count=ordinary.page_count,
        extracted_pages=ordinary.extracted_pages,
        rendered_chars=ordinary.rendered_chars,
        diagnostic_label=fallback_label,
        diagnostic_detail=fallback_detail,
        weak_extraction=ordinary.weak_extraction,
        engine=ordinary.engine,
        render_mode=ordinary.render_mode,
        path_label="Path A fallback",
        path_detail="routing suggested escalation, but ingest kept the ordinary pypdf path because Path B was unavailable or unusable",
        route_label=ordinary.route_label,
        route_detail=ordinary.route_detail,
    )


def extract_pdf_file(path: Path) -> str:
    return extract_pdf_details(path).text
