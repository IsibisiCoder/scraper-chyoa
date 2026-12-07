"""Save and load story trees in content.json."""

import json
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

from bs4 import BeautifulSoup

from chapter import Chapter, Links
from node import Node


def save_nodes(debug: bool | Any, queue: deque[Node], story) -> bool:
    """Save a story queue and its tree and chapter references to content.json."""
    filepath = Path(story.folderpath_story) / "content.json"
    if debug:
        print(f"saving to  {filepath}")

    node_indexes = {id(node): index for index, node in enumerate(queue)}
    chapter_indexes = {
        id(node.value): index
        for index, node in enumerate(queue)
        if node.value is not None
    }
    nodes = []
    for node in queue:
        chapter = node.value
        chapter_data = None
        if chapter is not None:
            chapter_data = {
                key: value
                for key, value in vars(chapter).items()
                if key not in {"config", "soup", "content", "meta", "links"}
            }
            chapter_data["soup"] = str(chapter.soup) if chapter.soup is not None else None
            chapter_data["content_is_html"] = hasattr(chapter.content, "find_all")
            chapter_data["content"] = (
                str(chapter.content)
                if chapter_data["content_is_html"]
                else chapter.content
            )
            chapter_data["meta"] = vars(chapter.meta) if chapter.meta is not None else None
            chapter_data["links"] = [
                {
                    "link_text": link.link_text,
                    "url": link.url,
                    "redirect": link.redirect,
                    "chapter_index": chapter_indexes.get(id(link.chapter)),
                }
                for link in chapter.links
            ]

        nodes.append({
            "value": chapter_data,
            "parent_index": node_indexes.get(id(node.parent)) if node.parent is not None else None,
            "children_indexes": [
                node_indexes[id(child)] for child in node.children if id(child) in node_indexes
            ],
        })

    with filepath.open("w", encoding="utf-8") as file:
        json.dump({"format_version": 1, "nodes": nodes}, file, ensure_ascii=False, indent=2)
    return True


def load_nodes(
    content_file: Path,
    chapter_factory: Callable[[dict[str, Any]], Any] | None = None,
    meta_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> deque[Node]:
    """Load chapters and restore their parent, child, and link references."""
    with content_file.open("r", encoding="utf-8") as file:
        saved_data: dict[str, Any] = json.load(file)

    saved_nodes: list[dict[str, Any]] = saved_data["nodes"]
    nodes: list[Node] = []
    for saved_node in saved_nodes:
        chapter_data = saved_node["value"]
        if chapter_data is None:
            nodes.append(Node(None))
            continue

        chapter_values: dict[str, Any] = dict(chapter_data)
        soup_html = chapter_values.pop("soup")
        content_html = chapter_values.pop("content")
        content_is_html = chapter_values.pop("content_is_html")
        meta_data = chapter_values.pop("meta")
        links_data = chapter_values.pop("links")

        if chapter_factory is None:
            chapter = SimpleNamespace(**chapter_values)
        else:
            chapter = chapter_factory(chapter_values)
            vars(chapter).update(chapter_values)
        chapter.soup = (
            BeautifulSoup(soup_html, "html.parser") if soup_html is not None else None
        )
        chapter.content = (
            BeautifulSoup(content_html, "html.parser").find()
            if content_is_html and content_html
            else content_html
        )
        if meta_data is None:
            chapter.meta = None
        elif meta_factory is None:
            chapter.meta = SimpleNamespace(**meta_data)
        else:
            chapter.meta = meta_factory(meta_data)
            vars(chapter.meta).update(meta_data)
        chapter.links = []
        for link_data in links_data:
            link = Links(link_data["link_text"], link_data["url"])
            link.redirect = link_data["redirect"]
            chapter.links.append(link)
        nodes.append(Node(chapter))

    for index, saved_node in enumerate(saved_nodes):
        parent_index = saved_node["parent_index"]
        if parent_index is not None:
            nodes[index].parent = nodes[parent_index]
        nodes[index].children = [
            nodes[child_index] for child_index in saved_node["children_indexes"]
        ]

    for index, saved_node in enumerate(saved_nodes):
        chapter_data = saved_node["value"]
        if chapter_data is None:
            continue
        for link, link_data in zip(nodes[index].value.links, chapter_data["links"]):
            chapter_index = link_data["chapter_index"]
            if chapter_index is not None:
                link.set_chapter(nodes[chapter_index].value)

    return deque(nodes)


def load_chyoa_nodes(debug: bool | Any, story) -> deque[Node]:
    """Load a story using the scraper's Chapter and Meta classes."""
    from meta import Meta

    filepath = Path(story.folderpath_story) / "content.json"
    if debug:
        print(f"loading from {filepath}")
    return load_nodes(
        filepath,
        chapter_factory=lambda chapter: Chapter(
            story.config,
            chapter.get("url"),
            chapter.get("chapter_id"),
            chapter.get("counter"),
        ),
        meta_factory=lambda _meta: Meta(debug),
    )
