import json
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup
from ebooklib import epub

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "src" / "tools" / "create-html-totalfile.py"


def _chapter(chapter_id, counter, title, text, links=None):
    return {
        "chapter_id": chapter_id,
        "counter": counter,
        "url": f"https://chyoa.com/chapter/{chapter_id}",
        "redirect": False,
        "links_checked": True,
        "title": title,
        "header1": "",
        "header2": "Example story",
        "content": f"<p>{text}</p>",
        "content_is_html": True,
        "soup": f"<html><body><main>{text}</main></body></html>",
        "meta": {
            "author": "",
            "published_time_short": "",
            "modified_time_short": "",
            "likes": "",
            "views": "",
            "tag": "",
            "description": "",
            "category": "",
            "pov": "",
            "language": "",
            "translate_from": "",
            "translate_with": "",
            "url": "",
        },
        "question": "",
        "filename": f"{counter:04d}-{title}.html",
        "parent_chapter_id": "",
        "links": links or [],
    }


def test_script_recreates_total_html_from_content_json(tmp_path):
    root = _chapter(
        123,
        1,
        "Start",
        "Root text",
        [
            {
                "link_text": "Continue",
                "url": "https://chyoa.com/chapter/456",
                "redirect": False,
                "chapter_index": 1,
            }
        ],
    )
    root["soup"] = (
        '<html><body><div class="cover"><img src="cover.jpg"></div>'
        "<main>Root text</main></body></html>"
    )
    child = _chapter(456, 2, "Next", "Child text")
    (tmp_path / "content.json").write_text(
        json.dumps(
            {
                "format_version": 1,
                "nodes": [
                    {"value": root, "parent_index": None, "children_indexes": [1]},
                    {"value": child, "parent_index": 0, "children_indexes": []},
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "Example-map.html").write_text("", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    output_file = tmp_path / "Example-total.html"
    assert result.returncode == 0, result.stderr
    assert output_file.is_file()
    html = BeautifulSoup(output_file.read_text(encoding="utf-8"), "html.parser")
    assert html.title is not None
    assert html.title.get_text() == "Example story"
    assert [chapter.get_text() for chapter in html.select("p.storyheader2")] == [
        "Example story",
        "Example story",
    ]
    assert "Root text" in html.get_text()
    assert "Child text" in html.get_text()
    assert html.select_one('.question-content a[href="#2"]') is not None


def test_script_recreates_epub_from_content_json_and_includes_images(tmp_path):
    root = _chapter(
        123,
        1,
        "Start",
        "Root text",
        [
            {
                "link_text": "Continue",
                "url": "https://chyoa.com/chapter/456",
                "redirect": False,
                "chapter_index": 1,
            }
        ],
    )
    child = _chapter(456, 2, "Next", "Child text")
    child["content"] = '<div><p>Child text</p><img src="assets/chapter.png"></div>'
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "chapter.png").write_bytes(b"png image data")
    (tmp_path / "content.json").write_text(
        json.dumps(
            {
                "format_version": 1,
                "nodes": [
                    {"value": root, "parent_index": None, "children_indexes": [1]},
                    {"value": child, "parent_index": 0, "children_indexes": []},
                ],
            }
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "src" / "tools" / "create-epub.py"),
         str(tmp_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    output_file = tmp_path / "Example_story.epub"
    assert result.returncode == 0, result.stderr
    assert output_file.is_file()
    book = epub.read_epub(output_file)
    epub_chapters = [
        item for item in book.get_items() if item.__class__.__name__ == "EpubHtml"
    ]
    assert len(epub_chapters) == 2
    assert "Root text" in epub_chapters[0].get_content().decode("utf-8")
    assert "Child text" in epub_chapters[1].get_content().decode("utf-8")
    assert book.get_item_with_href("assets/chapter.png") is not None
