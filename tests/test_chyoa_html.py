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


def make_total_node(chapter_id, title=None):
    node = make_node(chapter_id, title)
    node.value.header1 = f"Header {chapter_id}"
    node.value.header2 = f"Story {chapter_id}"
    node.value.counter = chapter_id
    node.value.soup = object()
    node.value.content = f"<p>Content {chapter_id}</p>"
    node.value.question = "What's next?"
    node.value.meta = SimpleNamespace(
        author="",
        published_time_short="",
        modified_time_short="",
        likes="",
        views="",
        tag="",
        description="",
        category="",
        pov="",
        language="",
        translate_from="",
        translate_with="",
        url="",
    )
    return node


def test_create_total_uses_internal_anchors_and_skips_redirect_chapters(tmp_path):
    root = make_total_node(1, "Root")
    child = make_total_node(2, "Child")
    sibling = make_total_node(3, "Sibling")
    redirect = make_total_node(4, "Redirect")
    root.add_child(child)
    root.add_child(sibling)
    root.add_child(redirect)
    root.value.links = [
        SimpleNamespace(link_text="Child", chapter=child.value, redirect=False),
        SimpleNamespace(link_text="Sibling", chapter=sibling.value, redirect=False),
        SimpleNamespace(link_text="Redirect to child", chapter=child.value, redirect=True),
    ]
    child.value.links = []
    sibling.value.links = []
    redirect.value.links = []

    story = SimpleNamespace(
        story_title="Test Story",
        story_image="",
        filename_map="Test-map.html",
        filename_total="Test-total.html",
        folderpath_story=str(tmp_path),
        personal_tags=None,
        root_chapter=root.value,
    )
    config = SimpleNamespace(
        version="test",
        translate=False,
        override_html_sites=True,
    )

    ChyoaHtml.create_total(False, story, root, config)

    with open(tmp_path / story.filename_total, encoding="utf-8") as total_file:
        soup = BeautifulSoup(total_file.read(), "html.parser")

    assert [chapter.get("id") for chapter in soup.select("p.storyheader2")] == ["1", "2", "3"]
    assert [link["href"] for link in soup.select(".map a")] == ["#1", "#2", "#3", "#2"]
    assert [link["href"] for link in soup.select(".question-content .list-item a")] == ["#2", "#3", "#2"]
    assert soup.find(id="4") is None
    previous_links = soup.select(".question-content .list-item-previous a")
    assert "#1" in [link["href"] for link in previous_links]
    chapter_ids = {chapter.get("id") for chapter in soup.select("p.storyheader2")}
    assert all(
        link["href"][1:] in chapter_ids
        for link in soup.select('a[href^="#"]')
        if link["href"] != "#"
    )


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
