import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

import translate


def test_translate_text_empty_and_ollama(monkeypatch):
    assert translate.translate_text(SimpleNamespace(), "") == ""

    config = SimpleNamespace(
        llm_system=translate.Llm_system.OLLAMA,
        llm_model="test-model",
        llm_question="Translate to {LANGUAGE}",
        translate_language="German",
    )
    monkeypatch.setattr(translate.ollama, "chat",
                        lambda **kwargs: {"message": {"content": "  Hallo Welt  "}})
    assert translate.translate_text(config, "Hello world") == "Hallo Welt"


def test_handle_html_file_missing_and_copy_translate(tmp_path, monkeypatch):
    missing = tmp_path / "missing.html"
    translate.handle_html_file(str(missing))

    html_file = tmp_path / "story.html"
    html_file.write_text(
        '<html><body><div class="storyheader1">One</div>'
        '<div class="storyheader2">Two</div>'
        '<div class="chapter-content">Three</div></body></html>',
        encoding="utf-8",
    )
    config = SimpleNamespace()
    monkeypatch.setattr(translate, "translate_text", lambda config, text: f"translated-{text}")
    translate.handle_html_file(str(html_file), config)
    assert "translated-One" in html_file.read_text(encoding="utf-8")

    source = tmp_path / "source"
    source.mkdir()
    (source / "a.html").write_text("<html></html>", encoding="utf-8")
    destination = translate.copy_translate_folder(str(source))
    assert Path(destination).is_dir()
    assert translate.copy_translate_folder(str(source)) == destination


def test_translate_paths_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(translate, "copy_translate_folder", lambda source: str(tmp_path))
    monkeypatch.setattr(translate, "handle_html_file", lambda path, *args: handled.append(path))

    handled = []
    translate.translate_paths({"translate": None})
    translate.translate_paths({"translate": "not-a-list"})
    translate.translate_paths({"translate": [123, str(tmp_path / "missing")]})
    assert handled == []

    html_file = tmp_path / "chapter.html"
    html_file.write_text("<html></html>", encoding="utf-8")
    translate.translate_paths({"translate": [str(tmp_path)]})
    assert handled == [str(html_file)]


def load_tool_module(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, Path(relative_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_html_scraper_helper_functions(tmp_path):
    module = load_tool_module("html_scraper_test", "src/html-scraper.py")

    assert module._tag_text("<p>Hello <b>world</b></p>") == "Hello world"
    assert module._escape_text('<a>& text</a>') == "&lt;a&gt;&amp; text&lt;/a&gt;"

    chapter = tmp_path / "0001-chapter.html"
    chapter.write_text(
        '<html><head><h1 class="storytitle">Story</h1></head><body>'
        '<aside></aside><p id="7" class="storyheader2">Chapter 1</p>'
        '<div class="chapterheader">One by Author</div>'
        '<div class="storyheader1">Title</div><section>Body</section></body></html>',
        encoding="utf-8",
    )
    details = module._chapter_details(chapter)
    assert details[0] == "7"
    assert "One" in details[1]
    assert "Story" in details[2]

    linked = module._link_chapters(
        '<a href="chapter.html">Next</a><a href="story-map.html">Map</a>',
        {"chapter.html": "9"},
    )
    assert 'href="#9"' in linked
    assert 'href="#toc"' in linked


def test_update_html_meta_helpers(tmp_path):
    module = load_tool_module("update_meta_test", "src/tools/update-html-meta.py")

    assert module._resolve_config_path(tmp_path / "missing.json") == tmp_path / "missing.json"
    html_path = tmp_path / "0001-chapter.html"
    html_path.write_text("<html></html>", encoding="utf-8")
    settings_dir = tmp_path / "personal"
    settings_dir.mkdir()
    settings_file = settings_dir / "Story_(123)_mytags.json"
    settings_file.write_text(
        '{"personal_tags":{"Rating":"Good","Empty":""}}',
        encoding="utf-8-sig",
    )

    candidates = module._story_name_candidates(html_path, True)
    assert "0001-chapter" in candidates or candidates

    tags = module._read_personal_tags(settings_file)
    assert tags == {"Rating": "Good", "Empty": ""}
    rendered = module._render_personal_tags(tags)
    assert "Rating" in rendered
    assert "Empty" not in rendered
