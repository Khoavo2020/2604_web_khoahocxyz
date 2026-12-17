from __future__ import annotations

from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOT = ROOT / "content"
ARTICLE_TEMPLATE_PATH = ROOT / "_templates" / "markdown-article.html"
CATEGORY_TEMPLATE_PATH = ROOT / "_templates" / "markdown-category.html"
SECTIONS_PATH = ROOT / "data" / "site-sections.json"
HOME_PAGE_PATH = ROOT / "index.html"
IMAGE_EXTENSIONS = {".svg", ".jpg", ".jpeg", ".png", ".webp", ".gif"}
PROMOTED_CATEGORY_ALIASES = {
    "home-xyz/01_sub_goc-nhin": "goc-nhin",
    "home-xyz/01_sub_lich-su": "lich-su",
    "home-xyz/01_sub_trend": "trend",
    "home-xyz/01_sub_y-hoc-suc-khoe": "y-hoc-suc-khoe",
}
HOMEPAGE_SECTION_CONFIG = [
    {"slug": "ung-dung-nang-suat", "title": "Ứng dụng - năng suất", "link": "ung-dung-nang-suat/index.html"},
    {"slug": "khoa-hoc", "link": "khoa-hoc/index.html"},
    {"slug": "kinh-te-hoc", "link": "kinh-te-hoc/index.html"},
    {"slug": "tam-ly-hoc", "link": "tam-ly-hoc/index.html"},
    {"slug": "triet-hoc", "link": "triet-hoc/index.html"},
    {"slug": "tinh-hoa-nhan-loai", "link": "tinh-hoa-nhan-loai/index.html"},
    {"slug": "tu-sach-nen-tang", "link": "tu-sach-nen-tang/index.html"},
    {"slug": "giao-duc", "link": "giao-duc/index.html"},
    {
        "slug": "goc-nhin",
        "section_key": "goc-nhin",
        "title": "Góc nhìn",
        "link": "goc-nhin/index.html",
    },
    {
        "slug": "lich-su",
        "section_key": "lich-su",
        "title": "Lịch sử",
        "link": "lich-su/index.html",
    },
    {
        "slug": "trend",
        "section_key": "trend",
        "title": "Trend",
        "link": "trend/index.html",
    },
    {
        "slug": "y-hoc-suc-khoe",
        "section_key": "y-hoc-suc-khoe",
        "title": "Y học - sức khỏe",
        "link": "y-hoc-suc-khoe/index.html",
    },
]

# Top-level directories to preserve (static pages or non-markdown sections)
PRESERVE_DIRS = {Path("tinh-hoa-nhan-loai"), Path("lich-am-duong"), Path("htit"), Path("thong-ke-tau-php"), Path("thong-ke-chuyen-bay-sgn")}
CATEGORY_CHILD_PAGES = {
    "triet-hoc": [
        {
            "slug": "01_sub_phuong-dong",
            "title": "Phương Đông",
            "description": "thân, tâm - cách con người nên sống",
            "href": "triet-hoc/01_sub_phuong-dong/index.html",
        },
        {
            "slug": "01_sub_phuong-tay",
            "title": "Phương Tây",
            "description": "logic, lập luận - cách thế giới vận hành",
            "href": "triet-hoc/01_sub_phuong-tay/index.html",
        },
        {
            "slug": "01_sub_tho-viet-nam",
            "title": "Thơ Việt Nam",
            "description": "",
            "href": "triet-hoc/01_sub_tho-viet-nam/index.html",
        },
        {
            "slug": "01_sub_tho-nuoc-ngoai",
            "title": "Thơ nước ngoài",
            "description": "",
            "href": "triet-hoc/01_sub_tho-nuoc-ngoai/index.html",
        },
    ],
    "giao-duc": [
        {
            "slug": "01_sub_iq-test",
            "title": "Test IQ",
            "description": "lý luận - khám phá",
            "href": "giao-duc/01_sub_iq-test/index.html",
            "icon": "fa-brain",
            "static": True,
        },
        {
            "slug": "01_sub_truyen-co-tich",
            "title": "Truyện cổ tích",
            "description": "",
            "href": "giao-duc/01_sub_truyen-co-tich/index.html",
        },
        {
            "slug": "01_sub_truyen-ngu-ngon",
            "title": "Truyện ngụ ngôn",
            "description": "",
            "href": "giao-duc/01_sub_truyen-ngu-ngon/index.html",
        },
        {
            "slug": "01_sub_truyen-cuoi",
            "title": "Truyện cười",
            "description": "",
            "href": "giao-duc/01_sub_truyen-cuoi/index.html",
        },
    ],
    "ung-dung-nang-suat": [
        {
            "slug": "01_sub_app-nang-suat",
            "title": "App năng suất",
            "description": "simple - effective",
            "href": "ung-dung-nang-suat/01_sub_app-nang-suat/index.html",
            "icon": "fa-th-large",
        },
        {
            "slug": "01_sub_dau-tu-chung-khoan",
            "title": "Đầu tư chứng khoán",
            "description": "tầm nhìn - dài hạn",
            "href": "ung-dung-nang-suat/01_sub_dau-tu-chung-khoan/index.html",
            "icon": "fa-paper-plane",
            # Buttons shown at the top of the subcategory page (same style as giao-duc).
            "links": [
                {"title": "Thống kê tàu PHP", "href": "thong-ke-tau-php/index.html"},
                {"title": "Chuyến bay SGN tại Đà Nẵng", "href": "thong-ke-chuyen-bay-sgn/index.html"},
            ],
        },
        {
            "slug": "01_sub_giao-duc-steam",
            "title": "Học - STEAM",
            "description": "thực hành - khám phá",
            "href": "ung-dung-nang-suat/01_sub_giao-duc-steam/index.html",
            "icon": "fa-rocket",
        },
        {
            "slug": "01_sub_giao-duc-tieng-anh",
            "title": "Học - Tiếng Anh",
            "description": "",
            "href": "ung-dung-nang-suat/01_sub_giao-duc-tieng-anh/index.html",
            "icon": "fa-language",
        },
    ],
    "tu-sach-nen-tang": [
        {
            "slug": "01_sub_sach-khoa-hoc",
            "title": "sách Khoa học",
            "description": "",
            "href": "tu-sach-nen-tang/01_sub_sach-khoa-hoc/index.html",
        },
        {
            "slug": "01_sub_sach-kinh-te-hoc",
            "title": "sách Kinh tế học",
            "description": "",
            "href": "tu-sach-nen-tang/01_sub_sach-kinh-te-hoc/index.html",
        },
        {
            "slug": "01_sub_sach-tam-ly-hoc",
            "title": "sách Tâm lý học",
            "description": "",
            "href": "tu-sach-nen-tang/01_sub_sach-tam-ly-hoc/index.html",
        },
        {
            "slug": "01_sub_sach-triet-hoc",
            "title": "sách Triết học",
            "description": "",
            "href": "tu-sach-nen-tang/01_sub_sach-triet-hoc/index.html",
        },
        {
            "slug": "01_sub_sach-xyz",
            "title": "sách xyz",
            "description": "",
            "href": "tu-sach-nen-tang/01_sub_sach-xyz/index.html",
        },
    ],
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_sections() -> dict[str, dict[str, str]]:
    items = json.loads(read_text(SECTIONS_PATH))
    return {item["slug"]: item for item in items}


def parse_front_matter(raw: str, source_path: Path) -> tuple[dict[str, str], str]:
    """Parse article metadata and report front matter errors with their source file."""
    raw = raw.removeprefix("\ufeff")
    raw = raw.replace("\r\n", "\n")
    source_label = source_path.relative_to(ROOT).as_posix()

    if not raw.startswith("---\n"):
        first_line = raw.split("\n", 1)[0].strip() or "(empty file)"
        raise ValueError(
            f"Invalid front matter in {source_label}: expected the first line to be --- "
            f"(found: {first_line!r})"
        )

    parts = raw.split("---\n", 2)
    if len(parts) < 3:
        raise ValueError(
            f"Invalid front matter in {source_label}: missing the closing --- delimiter"
        )

    front_matter = parts[1]
    body = parts[2].lstrip("\n")
    metadata: dict[str, str] = {}

    for line in front_matter.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(
                f"Invalid front matter in {source_label}: malformed metadata line {line!r}"
            )
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()

    return metadata, body


def render_inline(text: str) -> str:
    text = escape(text)
    # Support explicit <br> or <br/> tags
    text = text.replace("&lt;br&gt;", "<br />").replace("&lt;br/&gt;", "<br />")
    text = text.replace("__SUB_BULLET_INDENT__", '<span class="markdown-indent" aria-hidden="true"></span>')
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\s*\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def normalize_markdown_bullet(line: str) -> str:
    if line.startswith("  * "):
        return f"__SUB_BULLET_INDENT__◦ {line[4:].strip()}"
    if line.startswith("* "):
        return f"• {line[2:].strip()}"
    return line


def split_markdown_table_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]

    cells: list[str] = []
    current: list[str] = []
    escaped = False

    for char in line:
        if escaped:
            current.append(char)
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "|":
            cells.append("".join(current).strip())
            current = []
            continue
        current.append(char)

    if escaped:
        current.append("\\")
    cells.append("".join(current).strip())
    return cells


def is_markdown_table_row(line: str) -> bool:
    return "|" in line and len(split_markdown_table_row(line)) >= 2


def parse_markdown_table_alignment(line: str) -> list[str] | None:
    cells = split_markdown_table_row(line)
    alignments: list[str] = []

    for cell in cells:
        marker = re.sub(r"\s+", "", cell)
        if not re.fullmatch(r":?-{3,}:?", marker):
            return None
        if marker.startswith(":") and marker.endswith(":"):
            alignments.append("center")
        elif marker.endswith(":"):
            alignments.append("right")
        elif marker.startswith(":"):
            alignments.append("left")
        else:
            alignments.append("")

    return alignments


def render_table_cell(tag: str, value: str, alignment: str = "") -> str:
    align_attr = f' class="align-{alignment}"' if alignment else ""
    return f"<{tag}{align_attr}>{render_inline(value)}</{tag}>"


def render_markdown_table(header: list[str], alignments: list[str], rows: list[list[str]]) -> str:
    column_count = len(header)

    def normalize_row(row: list[str]) -> list[str]:
        return (row + [""] * column_count)[:column_count]

    header_html = "".join(
        render_table_cell("th", cell, alignments[index] if index < len(alignments) else "")
        for index, cell in enumerate(normalize_row(header))
    )
    body_rows = []
    for row in rows:
        cells = "".join(
            render_table_cell("td", cell, alignments[index] if index < len(alignments) else "")
            for index, cell in enumerate(normalize_row(row))
        )
        body_rows.append(f"<tr>{cells}</tr>")

    body_html = "".join(body_rows)
    return (
        '<div class="markdown-table-wrap">'
        '<table class="markdown-table">'
        f"<thead><tr>{header_html}</tr></thead>"
        f"<tbody>{body_html}</tbody>"
        "</table>"
        "</div>"
    )


def indent_block(text: str, level: int) -> str:
    prefix = "\t" * level
    lines = text.splitlines()
    res = []
    in_pre = False
    for line in lines:
        if "<pre" in line:
            res.append(f"{prefix}{line}")
            if "</pre>" not in line:
                in_pre = True
            continue
            
        if in_pre:
            if "</pre>" in line:
                res.append(f"{prefix}{line}")
                in_pre = False
            else:
                res.append(line)
        else:
            res.append(f"{prefix}{line}" if line else "")
    return "\n".join(res)


def render_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    html_parts: list[str] = []
    paragraph_lines: list[str] = []
    list_items: list[str] = []
    quote_lines: list[str] = []
    
    in_code_block = False
    code_lines: list[str] = []
    code_lang = ""

    def flush_paragraph() -> None:
        if paragraph_lines:
            text = "<br />".join(render_inline(line.strip()) for line in paragraph_lines)
            html_parts.append(f'<p class="markdown-paragraph">{text}</p>')
            paragraph_lines.clear()

    def flush_list() -> None:
        if list_items:
            items = "".join(f"<li>{render_inline(item)}</li>" for item in list_items)
            html_parts.append(f"<ul>{items}</ul>")
            list_items.clear()

    def flush_quote() -> None:
        if quote_lines:
            text = "<br />".join(render_inline(line.strip()) for line in quote_lines)
            html_parts.append(f"<blockquote><p>{text}</p></blockquote>")
            quote_lines.clear()

    index = 0
    while index < len(lines):
        raw_line = lines[index]
        line = raw_line.rstrip()
        line = normalize_markdown_bullet(line)
        stripped = line.strip()

        # Handle Code Blocks
        if stripped.startswith("```"):
            if in_code_block:
                # Escape code content but don't use render_inline
                html_parts.append(f'<pre><code class="language-{code_lang}">')
                html_parts.extend([escape(l) for l in code_lines])
                html_parts.append('</code></pre>')
                code_lines = []
                in_code_block = False
                code_lang = ""
            else:
                flush_paragraph()
                flush_list()
                flush_quote()
                in_code_block = True
                code_lang = stripped[3:].strip()
            index += 1
            continue

        if in_code_block:
            code_lines.append(raw_line)
            index += 1
            continue

        if not stripped:
            flush_paragraph()
            flush_list()
            flush_quote()
            index += 1
            continue

        if (
            is_markdown_table_row(stripped)
            and index + 1 < len(lines)
            and (alignments := parse_markdown_table_alignment(lines[index + 1].strip())) is not None
        ):
            flush_paragraph()
            flush_list()
            flush_quote()

            header = split_markdown_table_row(stripped)
            table_rows: list[list[str]] = []
            index += 2

            while index < len(lines):
                table_line = lines[index].rstrip()
                table_stripped = table_line.strip()
                if not table_stripped or not is_markdown_table_row(table_stripped):
                    break
                table_rows.append(split_markdown_table_row(table_stripped))
                index += 1

            html_parts.append(render_markdown_table(header, alignments, table_rows))
            continue

        if stripped.startswith("# "):
            flush_paragraph()
            flush_list()
            flush_quote()
            html_parts.append(f"<h2>{render_inline(stripped[2:])}</h2>")
            index += 1
            continue

        if stripped.startswith("## "):
            flush_paragraph()
            flush_list()
            flush_quote()
            html_parts.append(f"<h3>{render_inline(stripped[3:])}</h3>")
            index += 1
            continue

        if stripped.startswith("### "):
            flush_paragraph()
            flush_list()
            flush_quote()
            html_parts.append(f"<h4>{render_inline(stripped[4:])}</h4>")
            index += 1
            continue

        if stripped.startswith("- "):
            flush_paragraph()
            flush_quote()
            list_items.append(stripped[2:].strip())
            index += 1
            continue

        if stripped.startswith("> "):
            flush_paragraph()
            flush_list()
            quote_lines.append(stripped[2:].strip())
            index += 1
            continue

        if stripped == "---":
            flush_paragraph()
            flush_list()
            flush_quote()
            html_parts.append("<hr />")
            index += 1
            continue

        paragraph_lines.append(stripped)
        index += 1

    flush_paragraph()
    flush_list()
    flush_quote()
    return "\n".join(html_parts)


def root_prefix(output_path: Path) -> str:
    relative_path = output_path.relative_to(ROOT)
    return "../" * len(relative_path.parent.parts)


def resolve_asset(path_value: str, prefix: str) -> str:
    if not path_value:
        return ""
    if path_value.startswith(("http://", "https://", "/", "../", "./")):
        return path_value
    return f"{prefix}{path_value}"


def resolve_link(path_value: str, prefix: str) -> str:
    return resolve_asset(path_value, prefix)


def article_section_key(source_path: Path) -> str:
    parts = source_path.relative_to(CONTENT_ROOT).parts
    legacy_section_key = "/".join(parts[:2]) if len(parts) > 1 else parts[0]
    if legacy_section_key in PROMOTED_CATEGORY_ALIASES:
        return PROMOTED_CATEGORY_ALIASES[legacy_section_key]
    if len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0]


def article_image_dir(source_path: Path) -> Path:
    parts = source_path.relative_to(CONTENT_ROOT).parts
    category_slug = parts[0]
    if len(parts) > 2 and parts[1].startswith("01_sub_"):
        return CONTENT_ROOT / category_slug / parts[1] / "01_images"
    return CONTENT_ROOT / category_slug / "01_images"


def get_child_page(section_key: str) -> tuple[str, dict[str, str]] | None:
    if "/" not in section_key:
        return None

    parent_slug, child_slug = section_key.split("/", 1)
    for child in CATEGORY_CHILD_PAGES.get(parent_slug, []):
        if child["slug"] == child_slug:
            return parent_slug, child

    return None


def parent_section_href(parent_slug: str, prefix: str) -> str:
    if parent_slug == "home-xyz":
        return f"{prefix}index.html"
    return f"{prefix}{parent_slug}/index.html"


def parent_section_title(parent_slug: str, sections: dict[str, dict[str, str]]) -> str:
    if parent_slug == "home-xyz":
        return ""
    return sections.get(parent_slug, {}).get("title", parent_slug.replace("-", " ").title())


def find_content_image(source_path: Path) -> str:
    images_dir = article_image_dir(source_path)
    if not images_dir.exists():
        return ""

    candidates = sorted(images_dir.glob(f"{source_path.stem}.*"))
    for candidate in candidates:
        if candidate.suffix.lower() in IMAGE_EXTENSIONS:
            return candidate.relative_to(ROOT).as_posix()
    return ""


def ensure_generated_cover(source_path: Path) -> str:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate-covers.py"), str(source_path.relative_to(ROOT))],
        check=True,
        cwd=ROOT,
    )
    return find_content_image(source_path)


def resolve_article_image(source_path: Path, metadata: dict[str, str]) -> str:
    hero_image = metadata.get("hero_image", "").strip()
    if hero_image.startswith(("http://", "https://")):
        return hero_image

    if hero_image and hero_image != "-":
        hero_path = ROOT / hero_image
        if hero_path.exists():
            return hero_image.replace("\\", "/")

    content_image = find_content_image(source_path)
    if content_image:
        return content_image

    if hero_image == "-":
        return ensure_generated_cover(source_path)

    return ""


def derive_description(markdown_body: str) -> str:
    for block in re.split(r"\n\s*\n", markdown_body.strip()):
        line = " ".join(part.strip() for part in block.splitlines() if part.strip())
        if not line:
            continue
        if line.startswith(("#", ">", "- ")):
            continue
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", line)
        text = re.sub(r"`([^`]+)`", r"\1", text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"\*([^*]+)\*", r"\1", text)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue

        match = re.search(r"^(.+?[.!?…])(?:\s|$)", text)
        return match.group(1).strip() if match else text
    return ""


def collect_article_data(source_path: Path, sections: dict[str, dict[str, str]]) -> dict[str, str]:
    metadata, markdown_body = parse_front_matter(read_text(source_path), source_path)
    category_slug = source_path.relative_to(CONTENT_ROOT).parts[0]
    section_key = article_section_key(source_path)
    linked_section = metadata.get("section_link", "").split("/", 1)[0]
    if linked_section in PROMOTED_CATEGORY_ALIASES.values():
        section_key = linked_section
    section = sections.get(
        section_key,
        sections.get(
            category_slug,
            {
                "title": metadata.get("section_title", category_slug.replace("-", " ").title()),
                "tagline": metadata.get("header_subline", ""),
            },
        ),
    )

    title = metadata["title"]
    explicit_description = metadata.get("description", "").strip()
    description = explicit_description or derive_description(markdown_body)
    section_title = metadata.get("section_title", section["title"])
    section_link = metadata.get("section_link", f"{category_slug}/index.html")
    header_subline = metadata.get("header_subline", section["tagline"])
    back_link_label = metadata.get("back_link_label", f"â€¢ {section_title}")
    hero_image = resolve_article_image(source_path, metadata)
    parent_title = ""
    parent_link = ""
    child_page = get_child_page(section_key)

    if child_page:
        parent_slug, child = child_page
        parent_title = parent_section_title(parent_slug, sections)
        parent_link = parent_section_href(parent_slug, "")
        section_title = child["title"]
        section_link = child["href"]
        if not metadata.get("header_subline"):
            header_subline = child["description"]

    output_rel = metadata.get("output_path")
    if output_rel:
        # Replace <default> placeholder with the file's slug (filename without extension)
        file_slug = source_path.stem
        output_rel = output_rel.replace("<default>", file_slug)
        output_path = ROOT / output_rel
    else:
        output_path = ROOT / source_path.relative_to(CONTENT_ROOT).with_suffix("") / "index.html"

    author = metadata.get("author", "").strip()
    update_date = metadata.get("update_date", "").strip()
    title_sub = metadata.get("title_sub", "").strip()

    return {
        "title": title,
        "title_sub": title_sub,
        "description": description,
        "display_description": explicit_description,
        "category_slug": category_slug,
        "section_key": section_key,
        "output_path": str(output_path.relative_to(ROOT)).replace("\\", "/"),
        "hero_image": hero_image,
        "section_title": section_title,
        "section_link": section_link,
        "header_subline": header_subline,
        "parent_title": parent_title,
        "parent_link": parent_link,
        "back_link_label": back_link_label,
        "author": author,
        "update_date": update_date,
        "markdown_body": markdown_body,
    }


def build_article(source_path: Path, sections: dict[str, dict[str, str]]) -> dict[str, str]:
    article = collect_article_data(source_path, sections)
    title = article["title"]
    title_sub = article.get("title_sub", "")
    description = article["description"]
    display_description = article["display_description"]
    section_title = article["section_title"]
    header_subline = article["header_subline"]
    back_link_label = article["back_link_label"]
    hero_image = article["hero_image"]
    parent_title = article["parent_title"]
    parent_link = article["parent_link"]
    output_path = ROOT / article["output_path"]

    article_body = render_markdown(article["markdown_body"])
    prefix = root_prefix(output_path)
    hero_src = resolve_asset(hero_image, prefix)
    hero_block = (
        f'<span class="image main"><img src="{hero_src}" alt="" /></span>'
        if hero_src
        else ""
    )
    description_block = f"<p>{escape(display_description)}</p>" if display_description else ""
    title_sub_block = f'<p class="article-title-sub"><i>{escape(title_sub)}</i></p>' if title_sub else ""
    section_href = resolve_link(article["section_link"], prefix)
    parent_href = resolve_link(parent_link, prefix) if parent_link else ""
    breadcrumb_parts = [f'<a href="{prefix}index.html"><strong>&#x1F3E0; xyz</strong></a>']

    if parent_title and parent_href:
        breadcrumb_parts.append(f'<a href="{parent_href}"><strong>{escape(parent_title)}</strong></a>')

    breadcrumb_parts.append(f'<a href="{section_href}"><strong>{escape(section_title)}</strong></a>')
    article_header_block = (
        '<header id="header">'
        f'<div class="logo">{" &raquo; ".join(breadcrumb_parts)}</div>'
        '<ul class="icons">'
        '<li><a href="https://facebook.com/KhoaHoc.xyz" class="icon brands fa-facebook-f"><span class="label">Facebook</span></a></li>'
        f'<li><a href="{prefix}lich-am-duong/index.html" class="icon solid fa-calendar-alt"> » lịch âm<span class="label">Lịch âm dương</span></a></li>'
        '</ul>'
        '</header>'
    )

    author = article.get("author", "")
    update_date = article.get("update_date", "")
    section_href = resolve_link(article["section_link"], prefix)
    back_link_label = article["back_link_label"]

    footer_info = []
    if author:
        footer_info.append(f'<span class="author">{escape(author)}</span>')
    if update_date:
        calendar_link = f"{prefix}lich-am-duong/index.html"
        footer_info.append(f'<span class="date"><a href="{calendar_link}">{escape(update_date)}</a></span>')
    
    info_html = f'<div class="info">{" | ".join(footer_info)}</div>' if footer_info else ""
    back_link_html = f'<div class="back-link"><a href="{section_href}">{escape(back_link_label)}</a></div>'
    
    article_footer_block = f'<div class="article-footer">{back_link_html}{info_html}</div>'

    template = read_text(ARTICLE_TEMPLATE_PATH)
    values = {
        "PAGE_TITLE": title,
        "PAGE_TITLE_SUB_BLOCK": indent_block(title_sub_block, 6) if title_sub_block else "",
        "PAGE_DESCRIPTION": description,
        "PAGE_DESCRIPTION_BLOCK": indent_block(description_block, 6) if description_block else "",
        "SECTION_TITLE": section_title,
        "SECTION_LINK": section_href,
        "HEADER_SUBLINE": header_subline,
        "BACK_LINK_LABEL": back_link_label,
        "HERO_BLOCK": indent_block(hero_block, 6) if hero_block else "",
        "ARTICLE_BODY": indent_block(article_body, 6),
        "ARTICLE_FOOTER": indent_block(article_footer_block, 6) if article_footer_block else "",
        "ROOT_PREFIX": prefix,
        "ARTICLE_HEADER_BLOCK": indent_block(article_header_block, 5),
    }

    html = template
    for key, value in values.items():
        html = html.replace(f"{{{{{key}}}}}", value)

    write_text(output_path, html)
    return {key: value for key, value in article.items() if key != "markdown_body"}


def render_post_card(article: dict[str, str], category_index_path: Path) -> str:
    output_path = ROOT / article["output_path"]
    href = os.path.relpath(output_path, category_index_path.parent).replace("\\", "/")
    prefix = root_prefix(category_index_path)
    image_src = resolve_asset(article["hero_image"], prefix)
    image_block = f'<a href="{href}" class="image"><img src="{image_src}" alt=""></a>' if image_src else ""
    return (
        "<article>"
        f'<h3><a href="{href}">{escape(article["title"])}</a></h3>'
        '<div class="cover-item-body">'
        f"{image_block}"
        f"<p>{escape(article['description'])}</p>"
        "</div>"
        "</article>"
    )


def render_empty_post_state(message: str = "-") -> str:
    return (
        "<article>"
        f"<p>{escape(message)}</p>"
        "</article>"
    )


def render_productivity_child_page_cards(parent_slug: str, category_index_path: Path) -> str:
    child_pages = CATEGORY_CHILD_PAGES.get(parent_slug, [])
    if not child_pages:
        return ""

    cards: list[str] = []
    for child in child_pages:
        href = os.path.relpath(ROOT / child["href"], category_index_path.parent).replace("\\", "/")
        icon = child.get("icon", "fa-language")
        cards.append(
            "<article>"
            f'<a href="{href}" class="icon solid {escape(icon)}"><span class="label">{escape(child["title"])}</span></a>'
            '<div class="content">'
            f'<h3><a href="{href}">{escape(child["title"])}</a></h3>'
            f"<p>{escape(child['description'])}</p>"
            "</div>"
            "</article>"
        )

    return (
        '<div class="category-children-block">'
        '<div class="features">'
        + "".join(cards)
        + "</div>"
        '<header class="major" style="margin-top: 2em;">'
        # "<h2>Bài viết</h2>"
        "</header>"
        "</div>"
    )


def render_child_page_cards(parent_slug: str, category_index_path: Path) -> str:
    child_pages = CATEGORY_CHILD_PAGES.get(parent_slug, [])
    if not child_pages:
        return ""

    if parent_slug == "ung-dung-nang-suat":
        return render_productivity_child_page_cards(parent_slug, category_index_path)

    cards: list[str] = []
    for child in child_pages:
        href = os.path.relpath(ROOT / child["href"], category_index_path.parent).replace("\\", "/")
        cards.append(
            "<article class=\"category-child-card\">"
            f"<a href=\"{href}\">{escape(child['title'])}</a>"
            "</article>"
        )

    return (
        '<div class="category-children-block">'
        '<div class="category-child-grid">'
        + "".join(cards)
        + "</div>"
        "</div>"
    )


def render_link_cards(links: list[dict[str, str]], page_path: Path) -> str:
    if not links:
        return ""

    cards: list[str] = []
    for link in links:
        href = os.path.relpath(ROOT / link["href"], page_path.parent).replace("\\", "/")
        cards.append(
            "<article class=\"category-child-card\">"
            f"<a href=\"{href}\">{escape(link['title'])}</a>"
            "</article>"
        )

    return (
        '<div class="category-children-block">'
        '<div class="category-child-grid">'
        + "".join(cards)
        + "</div>"
        "</div>"
    )


def build_category_header(
    prefix: str,
    title: str,
    tagline: str,
    link_href: str,
    parent_title: str = "",
    parent_link_href: str = "",
) -> str:
    breadcrumb_parts = [f'<a href="{prefix}index.html"><strong>&#x1F3E0; xyz</strong></a>']

    if parent_title and parent_link_href:
        breadcrumb_parts.append(f'<a href="{parent_link_href}"><strong>{escape(parent_title)}</strong></a>')

    breadcrumb_parts.append(f'<a href="{link_href}"><strong>{escape(title)}</strong></a>')

    return (
        '<header id="header">'
        f'<div class="logo">{" &raquo; ".join(breadcrumb_parts)} &raquo; {escape(tagline)}</div>'
        '<ul class="icons">'
        '<li><a href="https://facebook.com/KhoaHoc.xyz" class="icon brands fa-facebook-f"><span class="label">Facebook</span></a></li>'
        f'<li><a href="{prefix}lich-am-duong/index.html" class="icon solid fa-calendar-alt"> » lịch âm<span class="label">Lịch âm dương</span></a></li>'
        "</ul>"
        "</header>"
    )


def build_category_pages(articles: list[dict[str, str]], sections: dict[str, dict[str, str]]) -> list[Path]:
    template = read_text(CATEGORY_TEMPLATE_PATH)
    built_paths: list[Path] = []

    for slug, section in sections.items():
        category_index_path = ROOT / slug / "index.html"
        prefix = root_prefix(category_index_path)
        section_articles = [article for article in articles if article["section_key"] == slug]
        posts_html = "\n".join(render_post_card(article, category_index_path) for article in section_articles)
        if not posts_html:
            posts_html = render_empty_post_state()
        children_block = render_child_page_cards(slug, category_index_path)
        header_html = section.get("header_html", "").replace("__ROOT_PREFIX__", prefix)
        if header_html:
            header_block = header_html
        else:
            header_block = build_category_header(prefix, section["title"], section["tagline"], "./index.html")
        values = {
            "CATEGORY_TITLE": section["title"],
            "CATEGORY_TAGLINE": section["tagline"],
            "CATEGORY_DESCRIPTION": section["description"],
            "CATEGORY_POSTS": posts_html,
            "CATEGORY_CHILDREN_BLOCK": children_block,
            "ROOT_PREFIX": prefix,
            "HEADER_BLOCK": header_block,
        }

        html = template
        for key, value in values.items():
            html = html.replace(f"{{{{{key}}}}}", value)

        write_text(category_index_path, html)
        built_paths.append(category_index_path)

    return built_paths


def build_subcategory_pages(articles: list[dict[str, str]], sections: dict[str, dict[str, str]]) -> list[Path]:
    template = read_text(CATEGORY_TEMPLATE_PATH)
    built_paths: list[Path] = []

    for parent_slug, child_pages in CATEGORY_CHILD_PAGES.items():
        for child in child_pages:
            if child.get("static"):
                continue
            section_key = f"{parent_slug}/{child['slug']}"
            child_articles = [article for article in articles if article["section_key"] == section_key]

            category_index_path = ROOT / child["href"]
            prefix = root_prefix(category_index_path)
            posts_html = "\n".join(render_post_card(article, category_index_path) for article in child_articles)
            if not posts_html:
                posts_html = render_empty_post_state()
            parent_title = parent_section_title(parent_slug, sections)
            header_block = build_category_header(
                prefix,
                child["title"],
                child["description"],
                "./index.html",
                parent_title=parent_title,
                parent_link_href=parent_section_href(parent_slug, prefix),
            )
            values = {
                "CATEGORY_TITLE": child["title"],
                "CATEGORY_TAGLINE": child["description"],
                "CATEGORY_DESCRIPTION": child["description"],
                "CATEGORY_POSTS": posts_html,
                "CATEGORY_CHILDREN_BLOCK": render_link_cards(child.get("links", []), category_index_path),
                "ROOT_PREFIX": prefix,
                "HEADER_BLOCK": header_block,
            }

            html = template
            for key, value in values.items():
                html = html.replace(f"{{{{{key}}}}}", value)

            write_text(category_index_path, html)
            built_paths.append(category_index_path)

    return built_paths


def build_homepage_payload(articles: list[dict[str, str]], sections: dict[str, dict[str, str]]) -> dict[str, object]:
    payload_sections: list[dict[str, object]] = []

    for config in HOMEPAGE_SECTION_CONFIG:
        slug = config["slug"]
        section = sections.get(slug, {})
        section_articles = [
            {
                "title": article["title"],
                "description": article["description"],
                "href": article["output_path"],
                "image": article["hero_image"],
            }
            for article in articles
            if article["section_key"] == config.get("section_key", slug)
        ]
        section_articles.sort(key=lambda item: item["href"])

        payload_sections.append(
            {
                "slug": slug,
                "title": config.get("title", section.get("title", slug.replace("-", " ").title())),
                "link": config["link"],
                "articles": section_articles,
            }
        )

    return {"sections": payload_sections}


def write_homepage_payload(articles: list[dict[str, str]], sections: dict[str, dict[str, str]]) -> None:
    html = read_text(HOME_PAGE_PATH)
    payload = json.dumps(build_homepage_payload(articles, sections), ensure_ascii=False, indent=2)
    pattern = r'(<script id="homepage-sections-data" type="application/json">)(.*?)(</script>)'

    def replace(match: re.Match[str]) -> str:
        return f"{match.group(1)}\n{payload}\n\t\t\t{match.group(3)}"

    updated_html, count = re.subn(pattern, replace, html, count=1, flags=re.DOTALL)
    if count != 1:
        raise ValueError("Could not find homepage data script tag in index.html")
    write_text(HOME_PAGE_PATH, updated_html)


def iter_markdown_files() -> list[Path]:
    return sorted(
        path
        for path in CONTENT_ROOT.rglob("*.md")
        # Files directly in content/ document the content workflow; articles
        # always belong to a category directory and require front matter.
        if (
            path.parent != CONTENT_ROOT
            and "01_images" not in path.relative_to(CONTENT_ROOT).parts
            and path.name.lower() != "readme.md"
            and not (
                path.parent.name in PROMOTED_CATEGORY_ALIASES.values()
                and path.stem == path.parent.name
            )
        )
    )


def cleanup_orphan_article_outputs(valid_paths: set[Path]) -> list[Path]:
    """Remove generated article index.html files that are not in `valid_paths`.

    This scans the workspace for `index.html` files under `ROOT` (excluding the
    homepage) and deletes those that were not produced in the current build.
    After removing the file, it will attempt to remove the parent folder if
    it becomes empty (walking up until ROOT or a non-empty directory).
    Returns a list of removed file paths.
    """
    removed: list[Path] = []
    for path in ROOT.rglob("**/index.html"):
        try:
            # Always keep the homepage
            if path == HOME_PAGE_PATH:
                continue

            # Keep preserved top-level directories (static pages)
            try:
                rel = path.relative_to(ROOT)
            except Exception:
                rel = path
            if rel.parts and Path(rel.parts[0]) in PRESERVE_DIRS:
                continue

            # Keep paths that are known-valid from the current build
            if path in valid_paths:
                continue

            # Remove the orphan index.html
            path.unlink()
            removed.append(path)

            # Remove empty parent directories up to ROOT
            parent = path.parent
            while parent != ROOT and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
        except Exception as exc:  # pragma: no cover - best-effort cleanup
            print(f"Warning: could not remove {path}: {exc}", file=sys.stderr)

    return removed


def main() -> None:
    sections = load_sections()
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    all_sources = iter_markdown_files()

    if target == "all":
        sources = all_sources
    else:
        source = Path(target)
        if not source.is_absolute():
            source = ROOT / source
        sources = [source]

    if not sources:
        raise SystemExit("No markdown files found in content/")

    articles = [build_article(source, sections) for source in sources]
    built_paths = [ROOT / article["output_path"] for article in articles]
    all_articles = articles if target == "all" else [collect_article_data(source, sections) for source in all_sources]
    category_paths = build_category_pages(all_articles, sections)
    subcategory_paths = build_subcategory_pages(all_articles, sections)
    write_homepage_payload(all_articles, sections)

    for path in built_paths:
        print(f"Built: {path.relative_to(ROOT)}")
    for path in category_paths:
        print(f"Built: {path.relative_to(ROOT)}")
    for path in subcategory_paths:
        print(f"Built: {path.relative_to(ROOT)}")
    print(f"Built: {HOME_PAGE_PATH.relative_to(ROOT)}")

    # Cleanup orphaned article outputs that are not present in `all_articles`.
    valid_paths: set[Path] = set(ROOT / article["output_path"] for article in all_articles)
    valid_paths.update(category_paths)
    valid_paths.update(subcategory_paths)
    valid_paths.update(
        ROOT / child["href"]
        for child_pages in CATEGORY_CHILD_PAGES.values()
        for child in child_pages
        if child.get("static")
    )
    valid_paths.add(HOME_PAGE_PATH)

    removed = cleanup_orphan_article_outputs(valid_paths)
    for path in removed:
        try:
            print(f"Removed orphan: {path.relative_to(ROOT)}")
        except Exception:
            print(f"Removed orphan: {path}")


if __name__ == "__main__":
    main()
