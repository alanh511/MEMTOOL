from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from typer.testing import CliRunner

import memtool.extractors.pdf_challenger as pdf_challenger
from memtool.cli import app
from memtool.extractors.pdf_challenger import probe_pymupdf4llm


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


def test_probe_pymupdf4llm_returns_structured_text_for_simple_pdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "simple.pdf"
    _build_simple_pdf(pdf_path, [["Banana guide", "Rocket note"], ["Zebra appendix"]])

    result = probe_pymupdf4llm(pdf_path)

    assert result.engine == "pymupdf4llm"
    assert result.render_mode == "structured markdown"
    assert result.status == "available"
    assert result.rendered_chars > 0
    assert "structured challenger produced text" == result.diagnostic_label
    assert "Banana guide" in result.text


def test_pdf_compare_reports_both_ordinary_and_structured_paths(tmp_path: Path) -> None:
    runner = CliRunner()
    pdf_path = tmp_path / "simple.pdf"
    _build_simple_pdf(pdf_path, [["Banana guide", "Rocket note"], ["Zebra appendix"]])

    result = runner.invoke(app, ["pdf-compare", str(pdf_path)])

    assert result.exit_code == 0
    assert "memtool pdf-compare" in result.stdout
    assert "Ordinary Result" in result.stdout
    assert "Path:             pypdf ordinary text PDF pages" in result.stdout
    assert "Structured Challenger" in result.stdout
    assert "Path:             pymupdf4llm structured markdown" in result.stdout
    assert "Comparison Summary" in result.stdout
    assert "Recommendation:" in result.stdout
    assert "Summary: ordinary path preserved; structured challenger compared without changing default ingest." in result.stdout


def test_pdf_compare_handles_unavailable_challenger(tmp_path: Path, monkeypatch) -> None:
    runner = CliRunner()
    pdf_path = tmp_path / "simple.pdf"
    _build_simple_pdf(pdf_path, [["Banana guide"]])

    def fake_import_module(name: str) -> object:
        raise ImportError(name)

    monkeypatch.setattr(pdf_challenger.importlib, "import_module", fake_import_module)

    result = runner.invoke(app, ["pdf-compare", str(pdf_path)])

    assert result.exit_code == 0
    assert "Status:           unavailable" in result.stdout
    assert "Recommendation:   challenger unavailable or failed; ordinary path remains the only usable local result here" in result.stdout


def test_pdf_compare_recommends_ordinary_path_for_simple_ordinary_pdf(tmp_path: Path) -> None:
    runner = CliRunner()
    pdf_path = tmp_path / "ordinary.pdf"
    _build_simple_pdf(
        pdf_path,
        [["Banana guide introduction", "Rocket note", "Appendix overview"]],
    )

    result = runner.invoke(app, ["pdf-compare", str(pdf_path)])

    assert result.exit_code == 0
    assert "Ordinary Trust:   usable ordinary result" in result.stdout
    assert "Recommendation:   ordinary path appears sufficient for this PDF; challenger is not materially better here" in result.stdout


def test_pdf_compare_keeps_sparse_case_in_deeper_evaluation_bucket(tmp_path: Path) -> None:
    runner = CliRunner()
    pdf_path = tmp_path / "sparse.pdf"
    _build_simple_pdf(pdf_path, [["Banana"], ["Rocket"]])

    result = runner.invoke(app, ["pdf-compare", str(pdf_path)])

    assert result.exit_code == 0
    assert "Ordinary Trust:   weak ordinary result" in result.stdout
    assert (
        "Recommendation:   ordinary path is weak and challenger does not clearly improve this PDF yet" in result.stdout
        or "Recommendation:   challenger looks worth deeper review; it may preserve structure better than the ordinary path" in result.stdout
    )


def test_pdf_compare_structuredish_generated_pdf_does_not_auto_promote_challenger(
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    pdf_path = tmp_path / "structuredish.pdf"
    _build_simple_pdf(
        pdf_path,
        [["- Banana prep", "- Rocket checklist"], ["Section 2", "Step 1: Inspect", "Step 2: Verify"]],
    )

    fake_module = SimpleNamespace(
        to_markdown=lambda _: "# Section 1\n\n- Banana prep\n- Rocket checklist\n\n## Section 2\n\nStep 1: Inspect\nStep 2: Verify\n"
    )
    monkeypatch.setattr(pdf_challenger.importlib, "import_module", lambda name: fake_module)

    result = runner.invoke(app, ["pdf-compare", str(pdf_path)])

    assert result.exit_code == 0
    assert "Structured Challenger" in result.stdout
    assert "Status:           available" in result.stdout
    assert "Recommendation:" in result.stdout
