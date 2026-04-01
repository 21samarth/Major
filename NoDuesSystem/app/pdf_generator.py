from __future__ import annotations

from io import BytesIO

PAGE_WIDTH = 595
PAGE_HEIGHT = 842
LEFT_MARGIN = 48
RIGHT_MARGIN = 548
BOTTOM_MARGIN = 56


def _to_latin1(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")


def _pdf_escape(text: str) -> str:
    text = _to_latin1(text)
    return (
        text.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("\r", "")
    )


def _approx_char_width(font_size: float, bold: bool = False) -> float:
    return font_size * (0.56 if bold else 0.5)


def _text_width(text: str, font_size: float, bold: bool = False) -> float:
    if not text:
        return 0.0
    return len(_to_latin1(text)) * _approx_char_width(font_size, bold)


def _hard_wrap_token(token: str, max_chars: int) -> list[str]:
    return [token[index : index + max_chars] for index in range(0, len(token), max_chars)] or [""]


def _wrap_text(text: str | None, max_width: float, font_size: float, bold: bool = False) -> list[str]:
    text = _to_latin1(str(text or "")).replace("\r", "")
    max_chars = max(1, int(max_width / _approx_char_width(font_size, bold)))
    wrapped: list[str] = []

    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            wrapped.append("")
            continue

        words = line.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and _text_width(candidate, font_size, bold) > max_width:
                wrapped.append(current)
                if _text_width(word, font_size, bold) <= max_width:
                    current = word
                else:
                    chunks = _hard_wrap_token(word, max_chars)
                    wrapped.extend(chunks[:-1])
                    current = chunks[-1]
            else:
                if _text_width(word, font_size, bold) > max_width:
                    chunks = _hard_wrap_token(word, max_chars)
                    if current:
                        wrapped.append(current)
                        current = ""
                    wrapped.extend(chunks[:-1])
                    current = chunks[-1]
                else:
                    current = candidate

        if current:
            wrapped.append(current)

    return wrapped or [""]


def _text_op(x: float, y: float, text: str, *, font: str = "F1", size: float = 12) -> str:
    return (
        "BT\n"
        f"/{font} {size:.2f} Tf\n"
        f"1 0 0 1 {x:.2f} {y:.2f} Tm\n"
        f"({_pdf_escape(text)}) Tj\n"
        "ET\n"
    )


def _line_op(x1: float, y1: float, x2: float, y2: float, width: float = 0.8) -> str:
    return (
        f"{width:.2f} w\n"
        f"{x1:.2f} {y1:.2f} m\n"
        f"{x2:.2f} {y2:.2f} l\n"
        "S\n"
    )


def _centered_x(text: str, left: float, right: float, size: float, bold: bool = False) -> float:
    available = max(0.0, right - left)
    return left + max(0.0, (available - _text_width(text, size, bold)) / 2)


def _right_aligned_x(text: str, right: float, size: float, bold: bool = False) -> float:
    return max(LEFT_MARGIN, right - _text_width(text, size, bold))


def _build_pdf(pages: list[str]) -> bytes:
    objects: list[bytes] = []

    def add_obj(payload: str) -> int:
        objects.append(payload.encode("latin-1"))
        return len(objects)

    catalog_id = add_obj("<< /Type /Catalog /Pages 2 0 R >>")
    assert catalog_id == 1

    pages_id = add_obj("<< /Type /Pages /Kids [] /Count 0 >>")
    assert pages_id == 2

    font_regular_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>")
    font_bold_id = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Times-Bold >>")

    page_obj_ids: list[int] = []

    for content_stream in pages:
        content_bytes = content_stream.encode("latin-1")
        content_obj = (
            f"<< /Length {len(content_bytes)} >>\nstream\n".encode("latin-1")
            + content_bytes
            + b"\nendstream"
        )
        objects.append(content_obj)
        content_id = len(objects)

        page_payload = (
            "<< /Type /Page"
            f" /Parent {pages_id} 0 R"
            f" /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}]"
            " /Resources << /Font <<"
            f" /F1 {font_regular_id} 0 R"
            f" /F2 {font_bold_id} 0 R"
            " >> >>"
            f" /Contents {content_id} 0 R"
            " >>"
        )
        page_id = add_obj(page_payload)
        page_obj_ids.append(page_id)

    kids = " ".join(f"{page_id} 0 R" for page_id in page_obj_ids)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("latin-1")

    out = BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

    offsets: list[int] = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{index} 0 obj\n".encode("latin-1"))
        out.write(obj)
        out.write(b"\nendobj\n")

    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.write(f"{offset:010d} 00000 n \n".encode("latin-1"))

    out.write(b"trailer\n")
    out.write(f"<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n".encode("latin-1"))
    out.write(b"startxref\n")
    out.write(f"{xref_pos}\n".encode("latin-1"))
    out.write(b"%%EOF\n")
    return out.getvalue()


def _row_value(row, attribute: str) -> str:
    explicit = getattr(row, attribute, None)
    if explicit and str(explicit).strip():
        return str(explicit).strip()
    status = getattr(row, "status", None)
    return str(status).strip() if status else "Pending"


def _subject_label(row) -> str:
    subject_label = getattr(row, "subject_label", None)
    if subject_label:
        return str(subject_label)

    code = str(getattr(row, "subject_code", "") or "").strip()
    name = str(getattr(row, "subject_name", "") or "").strip()
    if code and name:
        return f"{code}: {name}"
    return code or name or "N/A"


def _faculty_name(row) -> str:
    faculty = getattr(row, "faculty", None)
    faculty_user = getattr(faculty, "user", None)
    return getattr(faculty_user, "username", None) or "N/A"


def _student_name(nodues) -> str:
    student = getattr(nodues, "student", None)
    user = getattr(student, "user", None)
    return getattr(user, "username", None) or "N/A"


def _student_enrollment(nodues) -> str:
    student = getattr(nodues, "student", None)
    return getattr(student, "enrollment_no", None) or "N/A"


def _student_branch_year(nodues) -> str:
    student = getattr(nodues, "student", None)
    if student is None:
        return "N/A"
    branch = getattr(student, "branch", None) or "N/A"
    year = getattr(student, "year", None)
    if year:
        return f"{branch} / Year {year}"
    return branch


def _render_form_header(ops: list[str], nodues, settings, continuation: bool = False) -> None:
    title_suffix = " (Continued)" if continuation else ""
    ops.append(_text_op(_centered_x(settings.institution_name, LEFT_MARGIN, RIGHT_MARGIN, 14, True), 754, settings.institution_name, font="F2", size=14))
    ops.append(_text_op(_centered_x(settings.department_name, LEFT_MARGIN, RIGHT_MARGIN, 12.5, True), 728, settings.department_name, font="F2", size=12.5))
    ops.append(_text_op(_centered_x(settings.form_title + title_suffix, LEFT_MARGIN, RIGHT_MARGIN, 12, True), 696, settings.form_title + title_suffix, font="F2", size=12))
    ops.append(_text_op(_centered_x(settings.session_line, LEFT_MARGIN, RIGHT_MARGIN, 12, True), 678, settings.session_line, font="F2", size=12))
    if settings.set_line:
        ops.append(_text_op(_centered_x(settings.set_line, LEFT_MARGIN, RIGHT_MARGIN, 13, True), 658, settings.set_line, font="F2", size=13))
    if settings.course_line:
        ops.append(_text_op(_centered_x(settings.course_line, LEFT_MARGIN, RIGHT_MARGIN, 12, True), 642, settings.course_line, font="F2", size=12))

    student_name_label = f"{settings.student_name_label}:"
    enrollment_label = f"{settings.enrollment_label}:"
    branch_year_label = "Branch / Year:"

    ops.append(_text_op(72, 598, student_name_label, font="F1", size=12))
    ops.append(_line_op(178, 594, 540, 594, 0.8))
    ops.append(_text_op(184, 598, _student_name(nodues), font="F1", size=12))

    ops.append(_text_op(72, 568, enrollment_label, font="F1", size=12))
    ops.append(_line_op(182, 564, 540, 564, 0.8))
    ops.append(_text_op(188, 568, _student_enrollment(nodues), font="F1", size=12))

    ops.append(_text_op(72, 542, branch_year_label, font="F1", size=11))
    ops.append(_line_op(148, 538, 540, 538, 0.8))
    ops.append(_text_op(154, 542, _student_branch_year(nodues), font="F1", size=11))

    request_label = f"Request #{getattr(nodues, 'id', '')} | Status: {getattr(nodues, 'status', 'Pending')}"
    ops.append(_text_op(_right_aligned_x(request_label, 540, 10.5), 614, request_label, font="F2", size=10.5))


def _draw_table_header(ops: list[str], settings, x_positions: list[float], top_y: float) -> None:
    ops.append(_text_op(_centered_x(settings.dues_heading, x_positions[2], x_positions[-1], 11.5, True), top_y - 16, settings.dues_heading, font="F2", size=11.5))

    header_y = top_y - 42
    ops.append(_text_op(_centered_x(settings.subject_header, x_positions[0], x_positions[1], 10.5, True), header_y, settings.subject_header, font="F2", size=10.5))
    ops.append(_text_op(_centered_x(settings.faculty_header, x_positions[1], x_positions[2], 10.5, True), header_y, settings.faculty_header, font="F2", size=10.5))

    for label, left, right in (
        (settings.assignment_header, x_positions[2], x_positions[3]),
        (settings.lab_header, x_positions[3], x_positions[4]),
        (settings.quiz_header, x_positions[4], x_positions[5]),
    ):
        wrapped = _wrap_text(label, (right - left) - 8, 9.2, True)
        line_y = top_y - 31
        for line in wrapped:
            ops.append(_text_op(_centered_x(line, left, right, 9.2, True), line_y, line, font="F2", size=9.2))
            line_y -= 11


def _draw_table_grid(ops: list[str], x_positions: list[float], boundaries: list[float]) -> None:
    top = boundaries[0]
    bottom = boundaries[-1]

    for y in boundaries:
        ops.append(_line_op(x_positions[0], y, x_positions[-1], y, 0.8))

    for x in x_positions:
        ops.append(_line_op(x, top, x, bottom, 0.8))


def _draw_table_row(ops: list[str], x_positions: list[float], top_y: float, bottom_y: float, row) -> None:
    columns = [
        (_subject_label(row), x_positions[0], x_positions[1], 10.5, False, "left"),
        (_faculty_name(row), x_positions[1], x_positions[2], 10.5, False, "left"),
        (_row_value(row, "assignment_dues"), x_positions[2], x_positions[3], 10, False, "center"),
        (_row_value(row, "lab_dues"), x_positions[3], x_positions[4], 10, False, "center"),
        (_row_value(row, "quiz_dues"), x_positions[4], x_positions[5], 10, False, "center"),
    ]

    line_height = 12
    padding_x = 5
    start_y = top_y - 14

    for text, left, right, font_size, is_bold, align in columns:
        wrapped = _wrap_text(text, (right - left) - (padding_x * 2), font_size, is_bold)
        line_y = start_y
        for line in wrapped:
            if align == "center":
                x = _centered_x(line, left, right, font_size, is_bold)
            else:
                x = left + padding_x
            ops.append(_text_op(x, line_y, line, font="F2" if is_bold else "F1", size=font_size))
            line_y -= line_height


def _render_form_pages(nodues, student_rows, settings) -> list[str]:
    rows = student_rows or [nodues]
    pages_ops: list[list[str]] = []
    row_index = 0
    x_positions = [48, 244, 368, 428, 488, 548]

    while row_index < len(rows) or not pages_ops:
        ops: list[str] = ["0 g\n0 G\n"]
        _render_form_header(ops, nodues, settings, continuation=bool(pages_ops))

        top_y = 520
        _draw_table_header(ops, settings, x_positions, top_y)
        boundaries = [top_y, top_y - 24, top_y - 58]
        current_top = boundaries[-1]
        rows_on_page = 0

        while row_index < len(rows):
            row = rows[row_index]
            max_lines = max(
                len(_wrap_text(_subject_label(row), (x_positions[1] - x_positions[0]) - 10, 10.5)),
                len(_wrap_text(_faculty_name(row), (x_positions[2] - x_positions[1]) - 10, 10.5)),
                len(_wrap_text(_row_value(row, "assignment_dues"), (x_positions[3] - x_positions[2]) - 10, 10)),
                len(_wrap_text(_row_value(row, "lab_dues"), (x_positions[4] - x_positions[3]) - 10, 10)),
                len(_wrap_text(_row_value(row, "quiz_dues"), (x_positions[5] - x_positions[4]) - 10, 10)),
            )
            row_height = max(28, (max_lines * 12) + 8)
            if current_top - row_height < 170 and rows_on_page > 0:
                break

            bottom_y = current_top - row_height
            boundaries.append(bottom_y)
            _draw_table_row(ops, x_positions, current_top, bottom_y, row)
            current_top = bottom_y
            row_index += 1
            rows_on_page += 1

            if current_top < 170:
                break

        _draw_table_grid(ops, x_positions, boundaries)
        pages_ops.append(ops)

    footer_ops = pages_ops[-1]
    footer_ops.append(_line_op(72, 126, 228, 126, 0.8))
    footer_ops.append(_text_op(_centered_x(settings.footer_label, 72, 228, 12), 104, settings.footer_label, font="F1", size=12))

    return ["".join(page_ops) for page_ops in pages_ops]


def _build_detail_lines(nodues, comments) -> list[str]:
    lines = [
        f"Reference Request ID: {getattr(nodues, 'id', 'N/A')}",
        f"Subject: {_subject_label(nodues)}",
        f"Faculty: {_faculty_name(nodues)}",
        f"Overall Status: {getattr(nodues, 'status', 'Pending')}",
        f"Assignment / Presentation: {_row_value(nodues, 'assignment_dues')}",
        f"Lab File / Report: {_row_value(nodues, 'lab_dues')}",
        f"Quiz / Mini Project: {_row_value(nodues, 'quiz_dues')}",
        f"GitHub Link: {getattr(nodues, 'github_link', None) or 'N/A'}",
        f"Uploaded File: {getattr(nodues, 'file_name', '') or 'No file attached'}",
        "",
        "Final Description:",
    ]

    description = str(getattr(nodues, "final_description", "") or "").strip()
    if description:
        lines.extend(description.splitlines())
    else:
        lines.append("N/A")

    if comments:
        lines.extend(["", "Comments:"])
        for comment in comments:
            author = getattr(getattr(comment, "author", None), "username", "Unknown")
            role = getattr(getattr(comment, "author", None), "role", "user")
            created_at = getattr(comment, "created_at", None)
            when = created_at.strftime("%Y-%m-%d %H:%M") if created_at else ""
            lines.append(f"{when} - {author} ({role})")
            body = str(getattr(comment, "body", "") or "").strip()
            lines.extend(body.splitlines() or [""])
            lines.append("")

    return lines


def _render_detail_pages(nodues, comments) -> list[str]:
    detail_lines = _build_detail_lines(nodues, comments)
    wrapped_lines: list[str] = []

    for line in detail_lines:
        if not line:
            wrapped_lines.append("")
            continue
        wrapped_lines.extend(_wrap_text(line, RIGHT_MARGIN - LEFT_MARGIN, 11))

    pages: list[str] = []
    index = 0
    page_number = 1
    while index < len(wrapped_lines):
        ops: list[str] = ["0 g\n0 G\n"]
        title = "Reference Details" if page_number == 1 else f"Reference Details (Page {page_number})"
        ops.append(_text_op(LEFT_MARGIN, 804, title, font="F2", size=15))

        y = 782
        while index < len(wrapped_lines) and y >= BOTTOM_MARGIN:
            ops.append(_text_op(LEFT_MARGIN, y, wrapped_lines[index], font="F1", size=11))
            y -= 14
            index += 1

        pages.append("".join(ops))
        page_number += 1

    return pages


def generate_nodues_pdf(nodues, student_rows, comments, settings) -> bytes:
    pages = _render_form_pages(nodues, student_rows, settings)

    has_reference_details = any(
        [
            getattr(nodues, "github_link", None),
            getattr(nodues, "final_description", None),
            getattr(nodues, "file_name", None),
            comments,
        ]
    )
    if has_reference_details:
        pages.extend(_render_detail_pages(nodues, comments))

    return _build_pdf(pages)
