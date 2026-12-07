"""Rebuild a story's combined HTML file from its saved content.json."""

import argparse
import re
import sys
from pathlib import Path
from types import SimpleNamespace

SOURCE_DIR = Path(__file__).resolve().parents[1]
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from bs4.element import Tag
from chyoa_html import ChyoaHtml
from node import Node
from story import Story
from story_data import load_nodes


def _output_filename(directory: Path) -> str:
    map_files: list[Path] = sorted(directory.glob("*-map.html"))
    if map_files:
        return map_files[0].name.removesuffix("-map.html") + "-total.html"

    story_name = re.sub(r"_\(\d{4}-\d{2}-\d{2}\)$", "", directory.name)
    story_name = re.sub(r"_\(\d+\)$", "", story_name)
    return f"{story_name}-total.html"


def generate_total_html(directory: Path) -> Path:
    """Create and return the combined HTML file for a story directory."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Not a story directory: {directory}")

    content_file = directory / "content.json"
    if not content_file.is_file():
        raise FileNotFoundError(f"Story data not found: {content_file}")

    config = SimpleNamespace(
        version="recreated from content.json",
        translate=False,
        override_html_sites=True,
    )
    story = Story(config)
    story.folderpath_story = str(directory)
    nodes = load_nodes(content_file)
    root_node: Node | None = next(
        (node for node in nodes if node.parent is None and node.value is not None),
        None,
    )
    if root_node is None:
        raise ValueError(f"No root chapter found in {content_file}")

    root_chapter = root_node.value
    story.root_chapter = root_chapter
    story.story_title = root_chapter.header2 or directory.name
    story.story_header1 = root_chapter.header1
    story.story_header2 = root_chapter.header2
    story.filename_total = _output_filename(directory)
    story.filename_map = story.filename_total.removesuffix("-total.html") + "-map.html"
    story.story_image = ""

    if root_chapter.soup is not None:
        cover = root_chapter.soup.find("div", class_="cover")
        image = cover.find("img") if isinstance(cover, Tag) else None
        if isinstance(image, Tag):
            story.story_image = image.get("src", "")

    config.translate = bool(
        root_chapter.meta and getattr(root_chapter.meta, "translate_from", "")
    )
    ChyoaHtml.create_total(False, story, root_node, config)
    return directory / story.filename_total


def main():
    parser = argparse.ArgumentParser(
        description="Rebuild a story's *-total.html file from content.json."
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Story directory containing content.json",
    )
    args = parser.parse_args()

    try:
        output_file = generate_total_html(args.directory)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(f"Created: {output_file}")


if __name__ == "__main__":
    main()
