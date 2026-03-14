from __future__ import annotations

from io import BytesIO


def _to_latin1(text: str) -> str:
    # PDF text strings in this minimal generator are Latin-1 only.
    return text.encode("latin-1", "replace").decode("latin-1")


def _pdf_escape(text: str) -> str:
    text = _to_latin1(text)
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("\r", "")
    )


def _wrap_line(text: str, max_chars: int) -> list[str]:
    text = text.strip()
    if not text:
        return [""]

    words = text.split()
    lines: list[str] = []
    current: list[str] = []
    current_len = 0

    for word in words:
        word_len = len(word)
        if current and current_len + 1 + word_len > max_chars:
            lines.append(" ".join(current))
            current = [word]
            current_len = word_len
            continue

        if not current and word_len > max_chars:
            # Hard-wrap very long tokens (URLs etc.).
            start = 0
            while start < word_len:
                chunk = word[start : start + max_chars]
                lines.append(chunk)
                start += max_chars
            current = []
            current_len = 0
            continue

        if current:
            current.append(word)
            current_len += 1 + word_len
        else:
            current = [word]
            current_len = word_len

    if current:
        lines.append(" ".join(current))

    return lines


def _build_pdf(pages: list[str]) -> bytes:
    # Minimal multi-page PDF generator (Type1 fonts, text-only).
    objects: list[bytes] = []

    def add_obj(payload: str) -> int:
        objects.append(payload.encode("latin-1"))
        return len(objects)

    # 1: Catalog
    catalog_id = add_obj("<< /Type /Catalog /Pages 2 0 R >>")
    assert catalog_id == 1

    # 5/6: Fonts (referenced by pages)
    # We'll add them now to keep object numbering stable.
    pages_id = add_obj("<< /Type /Pages /Kids [] /Count 0 >>")  # placeholder, obj 2
    assert pages_id == 2

    # Page + content objects are added next.
    page_obj_ids: list[int] = []
    content_obj_ids: list[int] = []

    # Font objects.
    font_regular_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")  # obj 3? wait
    font_bold_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    # NOTE: We used placeholder pages as obj2, fonts as obj3/4, so first page starts at obj5.
    for content_stream in pages:
        content_bytes = content_stream.encode("latin-1")
        content_obj = (
            f"<< /Length {len(content_bytes)} >>\nstream\n".encode("latin-1")
            + content_bytes
            + b"\nendstream"
        )
        content_id = len(objects) + 2  # after adding page we will append content; adjust below

        # Add page object first, then content object (we need ids).
        # We don't know content object number yet without reserving, so we add page after content.
        # Reserve by adding content first, then page referencing it.
        objects.append(content_obj)
        actual_content_id = len(objects)
        content_obj_ids.append(actual_content_id)

        page_payload = (
            "<< /Type /Page"
            f" /Parent {pages_id} 0 R"
            " /MediaBox [0 0 595 842]"
            " /Resources << /Font <<"
            f" /F1 {font_regular_id} 0 R"
            f" /F2 {font_bold_id} 0 R"
            " >> >>"
            f" /Contents {actual_content_id} 0 R"
            " >>"
        )
        page_id = add_obj(page_payload)
        page_obj_ids.append(page_id)

    # Update Pages object (obj 2) with kids + count.
    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("latin-1")

    # Write PDF with xref table.
    out = BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

    offsets: list[int] = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode("latin-1"))
        out.write(obj)
        out.write(b"\nendobj\n")

    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    out.write(b"trailer\n")
    out.write(f"<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n".encode("latin-1"))
    out.write(b"startxref\n")
    out.write(f"{xref_pos}\n".encode("latin-1"))
    out.write(b"%%EOF\n")

    return out.getvalue()


def generate_nodues_pdf(nodues, comments) -> bytes:
    student_user = getattr(getattr(nodues, "student", None), "user", None)
    faculty_user = getattr(getattr(nodues, "faculty", None), "user", None)
    student_profile = getattr(nodues, "student", None)

    title = f"No Dues Request #{getattr(nodues, 'id', '')}"
    lines: list[str] = []

    lines.append(f"Status: {getattr(nodues, 'status', 'N/A')}")
    lines.append(f"Student: {getattr(student_user, 'username', 'N/A')}")
    lines.append(f"Enrollment No: {getattr(student_profile, 'enrollment_no', 'N/A')}")
    lines.append(f"Branch: {getattr(student_profile, 'branch', 'N/A')}")
    lines.append(f"Year: {getattr(student_profile, 'year', 'N/A')}")
    lines.append(f"Faculty: {getattr(faculty_user, 'username', 'N/A')}")
    lines.append(f"GitHub: {getattr(nodues, 'github_link', None) or 'N/A'}")
    lines.append("Final Description:")
    description = getattr(nodues, "final_description", None)
    description_text = str(description).strip() if description is not None else ""
    if description_text:
        lines.extend(description_text.splitlines())
    else:
        lines.append("N/A")
    lines.append("")
    lines.append("Comments:")

    if comments:
        for comment in comments:
            author = getattr(comment, "author", None)
            author_name = getattr(author, "username", "Unknown")
            author_role = getattr(author, "role", "user")
            created_at = getattr(comment, "created_at", None)
            created_label = created_at.strftime("%Y-%m-%d %H:%M") if created_at else ""
            body = getattr(comment, "body", "")
            lines.append(f"{created_label} - {author_name} ({author_role})")
            for wrapped in _wrap_line(body, 92):
                lines.append(f"  {wrapped}")
            lines.append("")
    else:
        lines.append("No comments yet.")

    # Build pages.
    max_chars = 92
    lines_per_page = 52

    wrapped_lines: list[str] = []
    for line in lines:
        if line == "":
            wrapped_lines.append("")
        else:
            wrapped_lines.extend(_wrap_line(line, max_chars))

    pages: list[list[str]] = []
    current: list[str] = []
    for line in wrapped_lines:
        if len(current) >= lines_per_page:
            pages.append(current)
            current = []
        current.append(line)
    if current:
        pages.append(current)

    pdf_pages: list[str] = []
    for page_index, page_lines in enumerate(pages, start=1):
        page_title = title if len(pages) == 1 else f"{title} (Page {page_index}/{len(pages)})"
        content_lines = [page_title] + [""] + page_lines

        # Content stream: header title in bold, then body in regular font.
        body_start_y = 790
        leading = 14
        text_lines = "\n".join(f"({_pdf_escape(line)}) Tj\nT*" for line in content_lines[2:])

        stream = (
            "BT\n"
            "/F2 16 Tf\n"
            "1 0 0 1 50 810 Tm\n"
            f"({_pdf_escape(page_title)}) Tj\n"
            "/F1 12 Tf\n"
            f"1 0 0 1 50 {body_start_y} Tm\n"
            f"{leading} TL\n"
            f"{text_lines}\n"
            "ET"
        )
        pdf_pages.append(stream)

    return _build_pdf(pdf_pages)
