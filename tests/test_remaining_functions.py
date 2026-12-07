import importlib.util
import json
import sys
from collections import deque
from types import SimpleNamespace
from pathlib import Path

import requests
from bs4 import BeautifulSoup

import main as project_main
import scraper
import util
from chyoa import Chyoa
from chyoa_html import ChyoaHtml
from meta import Meta
from node import Node
from personal_settings import PersonalSettings


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_project_main_scraper_loading_and_read_config(tmp_path, monkeypatch):
    project_main.main()

    missing = tmp_path / "missing.json"
    try:
        scraper.load_config_file(str(missing))
    except SystemExit:
        pass
    else:
        assert False

    config_path = tmp_path / "scraper.json"
    config_path.write_text(json.dumps({
        "login": {"login_url": "https://example.test/login"},
        "http_header": {},
        "personal_settings": {},
        "epub": {},
        "translation": {},
        "image": {},
    }), encoding="utf-8")
    loaded = scraper.load_config_file(str(config_path))
    config = scraper.read_config(loaded, "test")
    assert config.login["login_url"].endswith("/login")

    monkeypatch.setattr(scraper.login, "login", lambda *args: None)
    monkeypatch.setattr(sys, "argv", [
        "scraper.py",
        str(config_path),
        "https://chyoa.com/story/1",
    ])
    monkeypatch.setattr(scraper.Chyoa, "get_stories",
                        lambda self, debug, session, config, urls: urls.append("called"))
    scraper.main()


def test_chyoa_remaining_scrape_and_redirect_methods(monkeypatch):
    config = SimpleNamespace(
        waiting_time_between_downloads_of=0,
        waiting_time_between_downloads_until=0,
    )
    chapter = SimpleNamespace(
        url="/old",
        set_soup=lambda soup: setattr(chapter, "soup", soup),
    )
    root = SimpleNamespace(
        value=SimpleNamespace(set_redirect=lambda redirect, url, response_url: (
            setattr(root.value, "redirect", redirect),
            setattr(root.value, "redirect_url", response_url),
        ))
    )
    node = SimpleNamespace(value=chapter, parent=root)

    monkeypatch.setattr(Chyoa, "get_soup",
                        lambda self, session, config, url: (BeautifulSoup("<p>ok</p>", "html.parser"), "/new"))
    Chyoa().get_chapter_soup(False, object(), config, node)
    assert root.value.redirect is True
    assert root.value.redirect_url == "/new"

    node = Node(SimpleNamespace(linktext="x", url="/x", storyTitle="s",
                                chapter_title="c", filename="x.html",
                                follow=True))
    Chyoa().get_all_links(False, node)

    chapter_obj = SimpleNamespace(soup=BeautifulSoup("<div>empty</div>", "html.parser"),
                                  content=None)
    Chyoa.scape_meta
    Chyoa.scrape_content(False,
                         SimpleNamespace(chapter_htmltag="div", content_class="missing"),
                         chapter_obj)
    assert chapter_obj.content is None


def test_meta_direct_property_pairs_translation_and_json_error():
    meta = Meta(False)
    soup = BeautifulSoup(
        '<meta property="og:title" content="Title">'
        '<div class="pairs-columns info"><dt>POV</dt><dd>Third</dd></div>'
        '<script type="application/ld+json">{invalid}</script>',
        "html.parser",
    )
    config = SimpleNamespace(translate=False)
    assert meta.scrape_meta_property(soup, "og:title") == "Title"
    assert meta.scrape_meta_property(soup, "missing") == ""
    meta.scrape_pairs_columns(soup, config)
    assert meta.pov == "Third"
    meta.scrape_json(soup, config)

    config = SimpleNamespace(
        translate=True,
        language="",
        translate_language="de",
        llm_system=SimpleNamespace(value="test"),
        llm_model="model",
    )
    meta.set_translation_information(config)
    assert meta.language == "de"


def test_util_shadow_copy_css_and_download_helpers(tmp_path, monkeypatch):
    source_dir = tmp_path / "assets"
    source_dir.mkdir()
    source = source_dir / "source.css"
    source.write_text("body{}", encoding="utf-8")
    util.copy_css(False, str(tmp_path), str(source))
    assert (tmp_path / "source.css").read_text(encoding="utf-8") == "body{}"

    original = tmp_path / "image.jpg"
    original.write_bytes(b"image")
    config = SimpleNamespace(foldername_images_shadow_copy=str(tmp_path / "shadow"))
    story = SimpleNamespace(foldername_story_with_id="story")
    shadow = util.copy_shadow_image(config, story, str(original), "image.jpg")
    assert Path(shadow).is_file()
    assert util.copy_shadow_image(config, story, str(original), "image.jpg") == shadow

    config = SimpleNamespace(
        images_ignore_domain_url=["blocked"],
        show_skip_loading_image=False,
        connect_invalid_image_empty_image=False,
        show_error_loading_image=False,
    )
    story = SimpleNamespace(folderpath_image=str(tmp_path), images_replacement_url=[],
                            personal_settings=None)
    assert util.download_image(False, config, story, "blocked/image.jpg") == ""

    replacement = tmp_path / "replacement.jpg"
    replacement.write_bytes(b"replacement")
    story.images_replacement_url = [{"invalid_image_url": "bad.jpg",
                                     "replacement_url": str(replacement)}]
    config.foldername_image = "image"
    config.foldername_images_shadow_copy = ""
    config.connect_always_images = False
    assert util.download_image(False, config, story, "bad.jpg").startswith("image/")


def test_personal_settings_default_copy_and_missing(tmp_path):
    story = SimpleNamespace(foldername_story_with_id="story")
    default = tmp_path / "default_mytags.json"
    default.write_text(json.dumps({"personal_tags": {"rating": "good"}}),
                       encoding="utf-8")
    target = tmp_path / "story_mytags.json"
    config = SimpleNamespace(
        foldername_personal_settings=str(tmp_path),
        suffix_personal_settings="mytags",
        create_always_personal_settings_file=True,
        personal_settings_default_file=str(tmp_path / "default"),
    )
    settings = PersonalSettings(False, config, story)
    tags, images = settings.read_personal_settings()
    assert tags == {"rating": "good"}
    assert target.is_file()


def test_chyoa_html_small_helpers_and_create_html(tmp_path):
    meta = SimpleNamespace(
        author="Author", published_time_short="2024-01-01",
        modified_time_short="", likes="1", views="2", tag="tag",
        description="Description", category="Drama", pov="First",
        language="English", translate_from="", translate_with="",
        url="https://example.test",
    )
    value = SimpleNamespace(
        header1="Header 1", header2="Header 2", title="Chapter",
        meta=meta, filename="chapter.html", counter=1, chapter_id=1,
        links=[], content=BeautifulSoup("<p>Body</p>", "html.parser"),
        question="Question", redirect=False,
    )
    node = Node(value)
    story = SimpleNamespace(story_title="Story", story_image="", personal_tags={"Rating": "Good"},
                            filename_map="map.html", root_chapter=value)
    config = SimpleNamespace(version="test", translate=False, override_html_sites=True)

    htmltext = ChyoaHtml._create_html_head(config, [], story, node, True)
    htmltext = ChyoaHtml._create_html_body(config, story, htmltext, node, True)
    htmltext = ChyoaHtml._create_javascript(htmltext)
    assert any("Description" in part for part in htmltext)
    assert any("Document" not in part for part in htmltext)
    assert ChyoaHtml.create_html(config, story, node, True)


def test_html_scraper_generate_and_update_meta_tool(tmp_path):
    html_tool = load_module("html_tool_test", "src/html-scraper.py")
    chapter = tmp_path / "0001-Chapter.html"
    chapter.write_text(
        '<html><head><h1 class="storytitle">Story</h1></head><body>'
        '<aside></aside><p id="1" class="storyheader2">Chapter</p>'
        '<div class="chapterheader">One</div>'
        '<div class="storyheader1">Title</div><p>Body</p></body></html>',
        encoding="utf-8",
    )
    output = html_tool.generate_total_html(tmp_path)
    assert output.is_file()
    assert "Story" in output.read_text(encoding="utf-8")

    update_tool = load_module("update_tool_test", "src/tools/update-html-meta.py")
    story_dir = tmp_path / "Story_(123)"
    story_dir.mkdir()
    chapter = story_dir / "0001-Chapter.html"
    chapter.write_text(
        '<html><head></head><body><aside></aside><div class="personal-tags"></div></body></html>',
        encoding="utf-8",
    )
    settings_dir = tmp_path / "settings"
    settings_dir.mkdir()
    (settings_dir / "Story_(123)_mytags.json").write_text(
        '{"personal_tags":{"Rating":"Excellent"}}',
        encoding="utf-8",
    )
    update_tool.update_html(chapter, settings_dir, True)
