import json
from types import SimpleNamespace

from bs4 import BeautifulSoup

import util
from chapter import Chapter, Links
from config import Config, Llm_system
from meta import Meta
from node import Node
from personal_settings import PersonalSettings
from personal_tags import PersonalTags
from story import Story


def test_chapter_and_links_mutators():
    config = SimpleNamespace()
    chapter = Chapter(config, "https://example.test/old", 7, 3)
    chapter.add_link("Next", "https://example.test/old")

    link = chapter.links[0]
    chapter.set_redirect(True, "https://example.test/old", "https://example.test/new")
    assert link.redirect is True
    assert link.url == "https://example.test/new"

    target = Chapter(config, "https://example.test/target", 8, 4)
    link.set_chapter(target)
    chapter.set_links_checked(True)
    chapter.set_question("What next?")
    chapter.set_header("Header 1", "Header 2")
    chapter.set_title_and_meta("Chapter title", SimpleNamespace(author="Author"))
    chapter.set_filename("next.html")

    assert link.chapter is target
    assert chapter.links_checked is True
    assert chapter.question == "What next?"
    assert chapter.filename == "0003-Chapter_title-next.html"


def test_node_add_child_contains_and_check_all_chapters():
    root_value = SimpleNamespace(url="https://example.test/root", links=[], id=1)
    root = Node(root_value)
    child_value = SimpleNamespace(
        url="https://example.test/child",
        links=[],
        counter=2,
        chapter_id=2,
    )
    child = Node(child_value)
    root.add_child(child)
    root.add_child(child)

    assert root.children == [child]
    assert child.parent is root
    assert Node.contains(False, [root, child], "https://example.test/child") is child
    assert Node.contains(False, [root], "https://example.test/missing") is None

    link = Links("Continue", "https://example.test/child")
    root_value.links = [link]
    Node.check_all_chapters(False, [root, child])
    assert link.chapter is child_value


def test_llm_system_helpers_and_config_invalid_value():
    assert Llm_system.has_value("OLLAMA") is True
    assert Llm_system.from_string("LMSTUDIO") is Llm_system.LMSTUDIO
    try:
        Llm_system.from_string("unknown")
    except ValueError:
        pass
    else:
        assert False, "Unknown LLM system should raise"

    config = Config(
        "test", {}, "question", "chapter", "div", True, True, False, False,
        "/tmp", "image", False, "/tmp/shadow", False, "empty.png", False,
        True, True, True, False, 1, 2, "ua", "referer", "Image", "Cover",
        [], "personal", "tags", False, "default", llm_system="unknown",
    )
    assert config.llm_system is Llm_system.OLLAMA


def test_story_folder_methods(tmp_path):
    config = SimpleNamespace(folderpath_stories=str(tmp_path), foldername_image="image",
                             foldername_images_shadow_copy=str(tmp_path / "shadow"))
    story = Story(config, "https://chyoa.com.123")
    story.set_header("Story", "Header 1", "Header 2")
    story.set_personal_settings(object(), {"rating": "good"}, [])
    story.set(story_image="cover.jpg", filename="root.html", root_chapter=object())
    story.set_story_foldername("https://chyoa.com.123", "A Story")

    assert story.story_title == "Story"
    assert story.foldername_story_with_id == "A Story_(123)"
    assert story.filename_map == "A Story-map.html"
    assert story.filename_total == "A Story-total.html"

    story.create_folder("A Story")
    story.create_folder_image()
    story.create_folder_images_shadow_copy()
    assert (tmp_path / "A Story").is_dir()
    assert (tmp_path / "A Story" / "image").is_dir()
    assert story.check_folder_if_exists("A Story") is True


def test_meta_scraping_dates_pairs_json_and_translation():
    meta = Meta(False)
    soup = BeautifulSoup(
        """
        <html>
          <meta property="og:title" content="Story title">
          <meta property="article:published_time" content="2024-01-02T10:00:00">
          <meta property="article:modified_time" content="2024-01-03T10:00:00">
          <p class="synopsis">A synopsis</p>
          <div class="pairs-columns info"><dt>POV</dt><dd>First</dd><dt>Category</dt><dd>Drama</dd></div>
          <script type="application/ld+json">{"inLanguage":{"name":"English","alternateName":"en"},"keywords":"one,two","interactionStatistic":[{"interactionType":"https://schema.org/LikeAction","userInteractionCount":"12"},{"interactionType":"https://schema.org/WatchAction","userInteractionCount":"34"}]}</script>
        </html>
        """,
        "html.parser",
    )
    config = SimpleNamespace(translate=False)
    meta.scrape_meta_properties(soup, config)
    meta.scrape_json(soup, config)

    assert meta.title == "Story title"
    assert meta.published_time_short == "2024-01-02"
    assert meta.modified_time_short == "2024-01-03"
    assert meta.description == "A synopsis"
    assert meta.pov == "First"
    assert meta.category == "Drama"
    assert meta.language == "English"
    assert meta.likes == 12
    assert meta.views == 34


def test_personal_settings_and_tags(tmp_path):
    story = SimpleNamespace(foldername_story_with_id="A_Story_(123)")
    config = SimpleNamespace(
        foldername_personal_settings=str(tmp_path),
        foldername_personal_tags=str(tmp_path),
        suffix_personal_settings="mytags",
        create_always_personal_settings_file=False,
        personal_settings_default_file=None,
    )
    settings = PersonalSettings(False, config, story)
    assert settings.read_personal_settings() == (None, None)

    settings_path = tmp_path / "A_Story_(123)_mytags.json"
    settings_path.write_text(json.dumps({"personal_tags": {"rating": "good"}, "images": [{"x": "y"}]}),
                             encoding="utf-8")
    tags, images = settings.read_personal_settings()
    assert tags == {"rating": "good"}
    assert images == [{"x": "y"}]

    settings.write_personal_settings_with_ignore_url("bad.jpg", "good.jpg")
    content = json.loads(settings_path.read_text(encoding="utf-8-sig"))
    assert content["images"][-1] == {
        "invalid_image_url": "bad.jpg",
        "replacement_url": "good.jpg",
    }

    tag_reader = PersonalTags(False, config)
    assert tag_reader.read_personal_tags("A_Story_(123)") == {"rating": "good"}


def test_util_filename_save_and_image_helpers(tmp_path):
    assert util.get_unique_filename(False, str(tmp_path), "chapter", "html") == "chapter.html"
    (tmp_path / "chapter.html").write_text("old", encoding="utf-8")
    assert util.get_unique_filename(False, str(tmp_path), "chapter", "html") == "chapter_1.html"

    assert util.get_filename_from_url("https://example.test/a/image.jpg", str(tmp_path)).endswith(".jpg")
    assert util.get_filename_from_url("https://example.test/download?file=cover.png", str(tmp_path)) == "cover.png"

    replacements = [{"invalid_image_url": "bad.jpg", "replacement_url": "good.jpg"}]
    assert util.get_image_url_if_replacement_image_exists(replacements, "bad.jpg") == ("good.jpg", True)
    assert util.check_if_ignore_image(SimpleNamespace(images_ignore_domain_url=["blocked"]), "blocked/a.jpg")

    node = object()
    util.save(str(tmp_path), "saved.txt", node, ["hello", "world"], True)
    assert (tmp_path / "saved.txt").read_text(encoding="utf-8") == "helloworld"
