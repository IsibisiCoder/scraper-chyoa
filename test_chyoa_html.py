from types import SimpleNamespace

from bs4 import BeautifulSoup

from chyoa_html import ChyoaHtml
from node import Node


def make_node(chapter_id, title=None):
    title = title or f"Chapter {chapter_id}"
    chapter = SimpleNamespace(
        header1="",
        title=title,
        meta=SimpleNamespace(
            author="",
            published_time_short="",
            modified_time_short="",
        ),
        filename=f"{chapter_id}.html",
        chapter_id=chapter_id,
        redirect=False,
        links=[],
    )
    return Node(chapter)


def test_create_map_links_handles_deep_trees_without_recursion():
    root = make_node(0)
    current = root
    depth = 1500
    for chapter_id in range(1, depth):
        child = make_node(chapter_id)
        current.add_child(child)
        current = child

    htmltext = ChyoaHtml._create_map_links(False, root, [], True)

    assert sum(fragment == '<div class="node">' for fragment in htmltext) == depth
    assert sum(fragment == '<div class="item">' for fragment in htmltext) == depth
    assert htmltext.count("</div>") == depth * 3 - 1


def test_create_map_links_keeps_sibling_chapters_in_order():
    root = make_node(0)
    first_child = make_node(1)
    second_child = make_node(2)
    root.add_child(first_child)
    root.add_child(second_child)

    htmltext = ChyoaHtml._create_map_links(False, root, [], True)
    soup = BeautifulSoup("".join(htmltext), "html.parser")
    root_node = soup.find("div", class_="node")
    assert root_node is not None
    children = root_node.find("div", class_="children", recursive=False)
    assert children is not None
    child_nodes = children.find_all("div", class_="node", recursive=False)

    child_links = []
    for child in child_nodes:
        item = child.find("div", class_="item", recursive=False)
        assert item is not None
        link = item.find("a", recursive=False)
        assert link is not None
        child_links.append(link["href"])

    assert child_links == ["1.html", "2.html"]


def test_create_map_links_uses_parent_link_for_redirect_chapters():
    root = make_node(0)
    redirect = make_node(1)
    redirect.value.title = ""
    redirect.value.header1 = ""
    redirect.value.filename = ""
    redirect.value.meta = None
    redirect_child = make_node(2)
    redirect.add_child(redirect_child)
    root.add_child(redirect)

    target = SimpleNamespace(filename="existing-chapter.html")
    root.value.links.append(
        SimpleNamespace(
            redirect=True,
            chapter=target,
            url="https://chyoa.com/chapter/existing",
            link_text="Continue to the existing chapter",
        )
    )

    htmltext = ChyoaHtml._create_map_links(False, root, [], True)
    soup = BeautifulSoup("".join(htmltext), "html.parser")
    anchors = soup.find_all("a")

    assert [anchor.get_text() for anchor in anchors] == [
        "Chapter 0 - Chapter 0",
        "Continue to the existing chapter",
    ]
    assert anchors[1]["href"] == "existing-chapter.html"
