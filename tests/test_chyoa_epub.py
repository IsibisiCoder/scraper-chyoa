from types import SimpleNamespace

from chapter import Chapter, Links
from chyoa_epub import ChyoaEpub, epub
from meta import Meta
from node import Node


def make_chapter(chapter_id, counter, title):
    chapter = Chapter(None, f"https://chyoa.com/chapter/{chapter_id}", chapter_id, counter)
    chapter.title = title
    chapter.header1 = ""
    chapter.meta = Meta(False)
    chapter.content = f"<p>{title} content</p>"
    return chapter


def make_epub_config():
    return SimpleNamespace(
        foldername_image="images",
        include_meta_in_epub=True,
        include_url_in_epub=True,
    )


def make_story(tmp_path):
    image_path = tmp_path / "images"
    image_path.mkdir(exist_ok=True)
    return SimpleNamespace(
        story_title="Test Story",
        story_image="",
        folderpath_story=str(tmp_path),
        folderpath_image=str(image_path),
    )


def test_save_epub_uses_current_chapter_fields_and_redirect_targets(tmp_path):
    root_chapter = make_chapter(1, 1, "Root")
    target_chapter = make_chapter(2, 2, "Existing chapter")
    redirect_chapter = make_chapter(3, 3, "")
    redirect_chapter.content = ""
    redirect_chapter.meta = None

    root = Node(root_chapter)
    target = Node(target_chapter)
    redirect = Node(redirect_chapter)
    root.add_child(target)
    root.add_child(redirect)

    next_link = Links("Next chapter", target_chapter.url)
    next_link.set_chapter(target_chapter)
    redirect_link = Links("Back to existing chapter", redirect_chapter.url)
    redirect_link.set_redirect(True, target_chapter.url)
    redirect_link.set_chapter(target_chapter)
    root_chapter.links = [next_link, redirect_link]

    story = make_story(tmp_path)
    (tmp_path / "images" / "chapter-image.png").write_bytes(b"image")
    ChyoaEpub.save_epub(False, make_epub_config(), story, root)

    generated_epub = tmp_path / "Test_Story.epub"
    assert generated_epub.is_file()
    book = epub.read_epub(generated_epub)
    epub_chapters = [item for item in book.get_items() if item.__class__.__name__ == "EpubHtml"]
    assert len(epub_chapters) == 2
    assert [chapter.get_name() for chapter in epub_chapters] == [
        "chapter_1.xhtml",
        "chapter_2.xhtml",
    ]
    root_content = epub_chapters[0].get_content().decode("utf-8")
    target_content = epub_chapters[1].get_content().decode("utf-8")
    navigation = book.get_item_with_id("nav").get_content().decode("utf-8")
    assert "1.1 Root" in navigation
    assert "2.1 Existing chapter" in navigation
    assert "Root content" in root_content
    assert "Existing chapter content" in target_content
    assert 'href="chapter_2.xhtml"' in root_content
    assert "Back to existing chapter" in root_content
    assert "https://chyoa.com/chapter/3" not in root_content
    assert book.get_item_with_href("images/chapter-image.png") is not None


def test_save_epub_traverses_deep_node_tree_without_recursion(tmp_path, monkeypatch):
    import chyoa_epub

    depth = 1200
    root = Node(make_chapter(0, 0, "Chapter 0"))
    current = root
    for index in range(1, depth):
        child = Node(make_chapter(index, index, f"Chapter {index}"))
        current.add_child(child)
        current = child

    captured = {}
    monkeypatch.setattr(
        chyoa_epub.epub,
        "write_epub",
        lambda filename, book, options: captured.update(book=book),
    )

    ChyoaEpub.save_epub(False, make_epub_config(), make_story(tmp_path), root)

    epub_chapters = [item for item in captured["book"].get_items() if item.__class__.__name__ == "EpubHtml"]
    assert len(epub_chapters) == depth
