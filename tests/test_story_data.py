from collections import deque
from types import SimpleNamespace

from bs4 import BeautifulSoup

from chapter import Links
from node import Node
from story_data import load_nodes, save_nodes


def _chapter(title, content):
    return SimpleNamespace(
        url=f"https://chyoa.com/chapter/{title}",
        chapter_id=title,
        counter=1,
        redirect=False,
        links_checked=True,
        title=title,
        header1="",
        header2="Story",
        filename=f"{title}.html",
        parent_chapter_id="",
        soup=BeautifulSoup("<html><body><main>Story</main></body></html>", "html.parser"),
        content=BeautifulSoup(f"<main>{content}</main>", "html.parser").main,
        meta=SimpleNamespace(author="Author"),
        links=[],
    )


def test_save_and_load_nodes_restores_tree_and_chapter_links(tmp_path):
    root_chapter = _chapter("Root", "<p>Root content</p>")
    child_chapter = _chapter("Child", "<p>Child content</p>")
    root = Node(root_chapter)
    child = Node(child_chapter)
    root.add_child(child)
    link = Links("Continue", child_chapter.url)
    link.set_chapter(child_chapter)
    root_chapter.links.append(link)
    story = SimpleNamespace(folderpath_story=str(tmp_path))

    assert save_nodes(False, deque([root, child]), story)
    loaded_nodes = load_nodes(tmp_path / "content.json")
    loaded_root, loaded_child = loaded_nodes

    assert loaded_root.value.title == "Root"
    assert loaded_root.value.content.get_text() == "Root content"
    assert loaded_root.value.meta.author == "Author"
    assert loaded_root.children == [loaded_child]
    assert loaded_child.parent is loaded_root
    assert loaded_root.value.links[0].chapter is loaded_child.value
