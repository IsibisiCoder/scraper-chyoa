from collections import deque
from types import SimpleNamespace

from bs4 import BeautifulSoup

from chapter import Chapter
from chyoa import Chyoa
from meta import Meta
from node import Node
from story import Story


def test_save_and_load_nodes_restores_queue_and_tree(tmp_path):
    config = SimpleNamespace()
    story = Story(config, "https://chyoa.com/story/123")
    story.folderpath_story = str(tmp_path)

    root_chapter = Chapter(config, "https://chyoa.com/story/123", 1, 1)
    root_chapter.title = "Root chapter"
    root_chapter.filename = "0001-root.html"
    root_chapter.links_checked = True
    root_chapter.soup = BeautifulSoup("<html><body><main>Root</main></body></html>", "html.parser")
    root_chapter.content = root_chapter.soup.find("main")
    root_chapter.meta = Meta(False)
    root_chapter.meta.author = "Author"
    root = Node(root_chapter)

    child_chapter = Chapter(config, "https://chyoa.com/chapter/456", 2, 2)
    child_chapter.title = "Child chapter"
    child = Node(child_chapter)
    root.add_child(child)
    root_chapter.add_link("Continue", child_chapter.url)
    root_chapter.links[0].set_chapter(child_chapter)

    queue = deque([root, child])
    assert Chyoa.save_nodes(False, queue, story)

    loaded_queue = Chyoa.load_nodes(False, story)
    loaded_root, loaded_child = loaded_queue

    assert len(loaded_queue) == 2
    assert loaded_root.value.title == "Root chapter"
    assert loaded_root.value.filename == "0001-root.html"
    assert loaded_root.value.links_checked is True
    assert loaded_root.value.soup.main.get_text() == "Root"
    assert loaded_root.value.content.get_text() == "Root"
    assert loaded_root.value.meta.author == "Author"
    assert loaded_root.value.links[0].link_text == "Continue"
    assert loaded_root.value.links[0].chapter is loaded_child.value
    assert loaded_root.children == [loaded_child]
    assert loaded_child.parent is loaded_root
    assert loaded_child.value.url == child_chapter.url
