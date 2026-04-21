from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

import memtool.extractors.pdf_extractor as pdf_extractor
from memtool.cli import app
from memtool.extractors.pdf_challenger import StructuredPdfChallengeResult
from memtool.extractors.pdf_extractor import extract_pdf_file


def _escape_pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_simple_pdf(path: Path, pages: list[list[str]]) -> None:
    objects: list[bytes] = []

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

    kids_refs = []
    next_object = 3
    page_objects: list[tuple[int, int]] = []
    font_object = 3 + len(pages) * 2
    for _ in pages:
        page_obj = next_object
        content_obj = next_object + 1
        page_objects.append((page_obj, content_obj))
        kids_refs.append(f"{page_obj} 0 R")
        next_object += 2

    objects.append(
        f"<< /Type /Pages /Kids [{' '.join(kids_refs)}] /Count {len(pages)} >>".encode(
            "ascii"
        )
    )

    for page_lines, (page_obj, content_obj) in zip(pages, page_objects, strict=True):
        _ = page_obj
        content_lines = ["BT", "/F1 12 Tf", "72 720 Td"]
        for index, line in enumerate(page_lines):
            if index > 0:
                content_lines.append("0 -18 Td")
            content_lines.append(f"({_escape_pdf_text(line)}) Tj")
        content_lines.append("ET")
        content_stream = "\n".join(content_lines).encode("utf-8")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_object} 0 R >> >> /Contents {content_obj} 0 R >>".encode(
                "ascii"
            )
        )
        objects.append(
            b"<< /Length "
            + str(len(content_stream)).encode("ascii")
            + b" >>\nstream\n"
            + content_stream
            + b"\nendstream"
        )

    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode(
            "ascii"
        )
    )
    path.write_bytes(bytes(pdf))


def test_extract_pdf_file_renders_page_labeled_text(tmp_path: Path) -> None:
    path = tmp_path / "simple.pdf"
    _build_simple_pdf(path, [["Banana guide", "Rocket note"], ["Zebra appendix"]])

    text = extract_pdf_file(path)

    assert "page 1:" in text
    assert "Banana guide" in text
    assert "Rocket note" in text
    assert "page 2:" in text
    assert "Zebra appendix" in text


def test_extract_pdf_file_normalizes_noisy_whitespace(tmp_path: Path) -> None:
    path = tmp_path / "whitespace.pdf"
    _build_simple_pdf(path, [["Banana   guide", "", "   Rocket   note   "]])

    text = extract_pdf_file(path)

    assert "Banana guide" in text
    assert "Rocket note" in text
    assert "  " not in text


def test_ingest_search_and_inspect_work_for_ordinary_pdf(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "manual.pdf"
    _build_simple_pdf(
        pdf_path,
        [
            ["Banana guide", "Rocket note"],
            ["Appendix page", "Memtool ordinary PDF test"],
        ],
    )

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "banana"])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])
    doctor_result = runner.invoke(app, ["doctor"])

    assert ingest_result.exit_code == 0
    assert "manual.pdf" in ingest_result.stdout
    assert "(format=pdf, chunks=1" in ingest_result.stdout
    assert "chunking=800/120" in ingest_result.stdout
    assert "pdf=ordinary pdf extracted successfully" in ingest_result.stdout.lower()
    assert "route=stay on path a" in ingest_result.stdout.lower()
    assert "Limits:     file_size<=1000000 bytes rendered<=100000 chars" in ingest_result.stdout

    assert search_result.exit_code == 0
    assert "manual.pdf" in search_result.stdout
    assert "page 1:" in search_result.stdout.lower()

    assert inspect_result.exit_code == 0
    assert "Format:       pdf" in inspect_result.stdout
    assert "Render Mode:  ordinary text PDF pages" in inspect_result.stdout
    assert "PDF Outcome:  ordinary PDF extracted successfully" in inspect_result.stdout
    assert "PDF Detail:   extracted text from 2 of 2 page(s)" in inspect_result.stdout
    assert "PDF Path:     Path A" in inspect_result.stdout
    assert "PDF Route:    stay on Path A" in inspect_result.stdout
    assert "PDF Engine:   pypdf" in inspect_result.stdout
    assert "page 1:" in inspect_result.stdout.lower()
    assert "page 2:" in inspect_result.stdout.lower()

    assert doctor_result.exit_code == 0
    assert "Formats:      .txt, .md, .json, .csv, .pdf" in doctor_result.stdout
    assert "Formats Seen: .pdf=1" in doctor_result.stdout


def test_pdf_with_no_useful_text_is_reported_as_weak_extraction(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "empty.pdf"
    _build_simple_pdf(pdf_path, [[], []])

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])
    search_result = runner.invoke(app, ["search", "banana"])

    assert ingest_result.exit_code == 0
    assert "empty.pdf" in ingest_result.stdout
    assert "pdf=likely unsupported/harder pdf" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "PDF Outcome:  likely unsupported/harder PDF" in inspect_result.stdout
    assert "PDF Detail:   no useful text was extracted from any PDF page" in inspect_result.stdout
    assert "Extract Note: extracted text is weak" in inspect_result.stdout
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout


def test_sparse_but_complete_pdf_can_still_count_as_ordinary_success(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "sparse.pdf"
    _build_simple_pdf(pdf_path, [["Banana summary"], ["Rocket appendix"]])

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "pdf=ordinary pdf extracted successfully" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "PDF Outcome:  ordinary PDF extracted successfully" in inspect_result.stdout


def test_partial_page_extraction_is_reported_as_minimal_text(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "partial.pdf"
    _build_simple_pdf(pdf_path, [["Banana summary"], []])

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "pdf=pdf extracted minimal text" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "PDF Outcome:  PDF extracted minimal text" in inspect_result.stdout
    assert "some PDF pages produced no useful text" in inspect_result.stdout


def test_scientific_pdf_is_flagged_for_path_b_review(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "paper.pdf"
    _build_simple_pdf(
        pdf_path,
        [[
            "Abstract",
            "Introduction",
            "Methods",
            "Results",
            "Discussion",
            "References",
            "doi 10.1000/example",
        ]],
    )

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "path=path b" in ingest_result.stdout.lower()
    assert "route=flag for path b review" in ingest_result.stdout.lower()
    assert "pdf=complex pdf extracted through path b" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "Render Mode:  structured markdown" in inspect_result.stdout
    assert "PDF Path:     Path B" in inspect_result.stdout
    assert "PDF Route:    flag for Path B review" in inspect_result.stdout
    assert "PDF Engine:   pymupdf4llm" in inspect_result.stdout
    assert "scientific/reference-heavy text" in inspect_result.stdout


def test_high_page_count_pdf_is_flagged_for_path_b_review(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "long.pdf"
    _build_simple_pdf(pdf_path, [["Banana guide"], ["Rocket note"], ["Zebra appendix"]])

    monkeypatch.setattr(pdf_extractor, "PATH_B_PAGE_COUNT_THRESHOLD", 2)

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "path=path b" in ingest_result.stdout.lower()
    assert "route=flag for path b review" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "Render Mode:  structured markdown" in inspect_result.stdout
    assert "PDF Path:     Path B" in inspect_result.stdout
    assert "PDF Route:    flag for Path B review" in inspect_result.stdout
    assert "page count above ordinary range (3 pages)" in inspect_result.stdout


def test_giant_weak_pdf_is_flagged_for_path_c_only_if_path_b_fails(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "giant-empty.pdf"
    _build_simple_pdf(pdf_path, [[], [], [], []])

    monkeypatch.setattr(pdf_extractor, "PATH_B_PAGE_COUNT_THRESHOLD", 2)
    monkeypatch.setattr(pdf_extractor, "PATH_C_PAGE_COUNT_THRESHOLD", 4)

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "path=path a fallback" in ingest_result.stdout.lower()
    assert "route=flag for path c only if path b fails" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "PDF Path:     Path A fallback" in inspect_result.stdout
    assert "PDF Route:    flag for Path C only if Path B fails" in inspect_result.stdout


def test_giant_weak_pdf_promotes_to_path_c_when_marker_succeeds(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "giant-hard.pdf"
    _build_simple_pdf(pdf_path, [[], [], [], []])

    monkeypatch.setattr(pdf_extractor, "PATH_B_PAGE_COUNT_THRESHOLD", 2)
    monkeypatch.setattr(pdf_extractor, "PATH_C_PAGE_COUNT_THRESHOLD", 4)
    monkeypatch.setattr(
        pdf_extractor,
        "probe_pymupdf4llm",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="failed",
            diagnostic_label="structured challenger failed",
            diagnostic_detail="pymupdf4llm crashed on this PDF",
        ),
    )
    monkeypatch.setattr(
        pdf_extractor,
        "probe_marker",
        lambda path: StructuredPdfChallengeResult(
            text="# Chapter 1\n\nBanana table\n\nComet appendix",
            rendered_chars=42,
            engine="marker",
            render_mode="heavy structured markdown",
            status="available",
            diagnostic_label="heavy fallback produced text",
            diagnostic_detail="marker returned 42 char(s) of structured text",
        ),
    )

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])
    search_result = runner.invoke(app, ["search", "banana"])

    assert ingest_result.exit_code == 0
    assert "path=path c" in ingest_result.stdout.lower()
    assert "pdf=hard pdf extracted through path c" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "Render Mode:  heavy structured markdown" in inspect_result.stdout
    assert "PDF Path:     Path C" in inspect_result.stdout
    assert "PDF Engine:   marker" in inspect_result.stdout
    assert "Path B could not be used because pymupdf4llm crashed on this pdf" in inspect_result.stdout
    assert search_result.exit_code == 0
    assert "giant-hard.pdf" in search_result.stdout


def test_giant_weak_pdf_promotes_to_path_d_when_unstructured_succeeds(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "giant-hard.pdf"
    _build_simple_pdf(pdf_path, [[], [], [], []])

    monkeypatch.setattr(pdf_extractor, "PATH_B_PAGE_COUNT_THRESHOLD", 2)
    monkeypatch.setattr(pdf_extractor, "PATH_C_PAGE_COUNT_THRESHOLD", 4)
    monkeypatch.setattr(
        pdf_extractor,
        "probe_pymupdf4llm",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="failed",
            diagnostic_label="structured challenger failed",
            diagnostic_detail="pymupdf4llm crashed on this PDF",
        ),
    )
    monkeypatch.setattr(
        pdf_extractor,
        "probe_marker",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="marker",
            render_mode="heavy structured markdown",
            status="failed",
            diagnostic_label="heavy fallback failed",
            diagnostic_detail="marker dependency mismatch",
        ),
    )
    monkeypatch.setattr(
        pdf_extractor,
        "probe_unstructured",
        lambda path: StructuredPdfChallengeResult(
            text="Banana notes\n\nComet appendix",
            rendered_chars=28,
            engine="unstructured",
            render_mode="partitioned elements text",
            status="available",
            diagnostic_label="deep fallback produced text",
            diagnostic_detail="unstructured returned 28 char(s) of text",
        ),
    )

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])
    search_result = runner.invoke(app, ["search", "banana"])

    assert ingest_result.exit_code == 0
    assert "path=path d" in ingest_result.stdout.lower()
    assert "pdf=hard pdf extracted through path d" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "Render Mode:  partitioned elements text" in inspect_result.stdout
    assert "PDF Path:     Path D" in inspect_result.stdout
    assert "PDF Engine:   unstructured" in inspect_result.stdout
    assert "Path C could not be used because marker dependency mismatch" in inspect_result.stdout
    assert search_result.exit_code == 0
    assert "giant-hard.pdf" in search_result.stdout


def test_giant_weak_pdf_reports_path_d_unavailable_when_unstructured_cannot_start(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "giant-hard.pdf"
    _build_simple_pdf(pdf_path, [[], [], [], []])

    monkeypatch.setattr(pdf_extractor, "PATH_B_PAGE_COUNT_THRESHOLD", 2)
    monkeypatch.setattr(pdf_extractor, "PATH_C_PAGE_COUNT_THRESHOLD", 4)
    monkeypatch.setattr(
        pdf_extractor,
        "probe_pymupdf4llm",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="failed",
            diagnostic_label="structured challenger failed",
            diagnostic_detail="pymupdf4llm crashed on this PDF",
        ),
    )
    monkeypatch.setattr(
        pdf_extractor,
        "probe_marker",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="marker",
            render_mode="heavy structured markdown",
            status="failed",
            diagnostic_label="heavy fallback failed",
            diagnostic_detail="transformers dependency mismatch",
        ),
    )
    monkeypatch.setattr(
        pdf_extractor,
        "probe_unstructured",
        lambda path: StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="unstructured",
            render_mode="partitioned elements text",
            status="failed",
            diagnostic_label="deep fallback failed",
            diagnostic_detail="missing unstructured_inference",
        ),
    )

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    inspect_result = runner.invoke(app, ["inspect", str(pdf_path)])

    assert ingest_result.exit_code == 0
    assert "path=path a fallback" in ingest_result.stdout.lower()
    assert "pdf=path d unavailable; ordinary path kept" in ingest_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "PDF Path:     Path A fallback" in inspect_result.stdout
    assert "PDF Outcome:  Path D unavailable; ordinary path kept" in inspect_result.stdout
    assert "transformers dependency mismatch" in inspect_result.stdout
    assert "missing unstructured_inference" in inspect_result.stdout


def test_updated_pdf_replaces_old_search_hits(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "manual.pdf"
    _build_simple_pdf(pdf_path, [["Banana rocket zebra"]])

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    _build_simple_pdf(pdf_path, [["Banana comet zebra"]])

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    old_search_result = runner.invoke(app, ["search", "rocket"])
    new_search_result = runner.invoke(app, ["search", "comet"])
    doctor_result = runner.invoke(app, ["doctor"])

    assert ingest_result.exit_code == 0
    assert "UPDATED" in ingest_result.stdout
    assert "Updated:    1" in ingest_result.stdout
    assert old_search_result.exit_code == 0
    assert "Results: 0 hits." in old_search_result.stdout
    assert new_search_result.exit_code == 0
    assert "manual.pdf" in new_search_result.stdout
    assert "[comet]" in new_search_result.stdout.lower()
    assert doctor_result.exit_code == 0
    assert "Last Ingest:  seen=1 indexed=0 updated=1 skipped=0 failed=0" in doctor_result.stdout


def test_deleted_pdf_is_pruned_from_search_and_status(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    pdf_path = source_dir / "manual.pdf"
    _build_simple_pdf(pdf_path, [["Banana rocket zebra"]])

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    pdf_path.unlink()

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "banana"])
    status_result = runner.invoke(app, ["status"])

    assert ingest_result.exit_code == 0
    assert "Files seen: 0" in ingest_result.stdout
    assert "Summary: 0 file(s), 0 indexed, 0 updated, 0 skipped, 0 failed." in ingest_result.stdout
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout
    assert status_result.exit_code == 0
    assert "Documents:           0" in status_result.stdout
    assert "Chunks:              0" in status_result.stdout
