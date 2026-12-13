"""Rebuild a story's EPUB from its saved content.json."""

import argparse
import sys
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

from bs4 import BeautifulSoup

SOURCE_DIR = Path(__file__).resolve().parents[1]
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from chyoa_epub import ChyoaEpub
from node import Node
from story_data import load_nodes


def _find_image_folder(directory: Path, nodes: Iterable[Node]) -> str:
    for node in nodes:
        chapter = node.value
        if chapter is None or not chapter.content:
            continue
        soup = BeautifulSoup(str(chapter.content), "html.parser")
        for image in soup.find_all("img", src=True):
            source = image["src"]
            if not isinstance(source, str) or source.startswith(("//", "data:")):
                continue
            image_path = PurePosixPath(source)
            if image_path.is_absolute() or ".." in image_path.parts:
                continue
            folder = image_path.parent
            if folder != PurePosixPath(".") and (directory / folder).is_dir():
                return folder.as_posix()

    return "image"


def generate_epub(
    directory: Path,
    image_folder: str | None = None,
    include_url: bool = True,
    include_meta: bool = True,
) -> Path:
    """Create and return an EPUB file from a story directory."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Not a story directory: {directory}")

    content_file = directory / "content.json"
    if not content_file.is_file():
        raise FileNotFoundError(f"Story data not found: {content_file}")

    nodes = load_nodes(content_file)
    root_node: Node | None = next(
        (node for node in nodes if node.parent is None and node.value is not None),
        None,
    )
    if root_node is None:
        raise ValueError(f"No root chapter found in {content_file}")

    selected_image_folder = image_folder or _find_image_folder(directory, nodes)
    image_path = PurePosixPath(selected_image_folder)
    if image_path.is_absolute() or ".." in image_path.parts:
        raise ValueError("Image folder must be a relative path inside the story folder")

    root_chapter = root_node.value
    story = SimpleNamespace(
        story_title=root_chapter.header2 or root_chapter.title or directory.name,
        story_image="",
        folderpath_story=str(directory),
        folderpath_image=str(directory / image_path),
    )
    config = SimpleNamespace(
        foldername_image=image_path.as_posix(),
        include_url_in_epub=include_url,
        include_meta_in_epub=include_meta,
    )
    epub_path = ChyoaEpub.save_epub(False, config, story, root_node)
    return Path(epub_path)


def main():
    parser = argparse.ArgumentParser(
        description="Create an EPUB from a story's saved content.json."
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Story directory containing content.json",
    )
    parser.add_argument(
        "--image-folder",
        help="Image folder relative to the story directory (auto-detected by default)",
    )
    parser.add_argument(
        "--include-url",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Include original chapter URLs (default: enabled)",
    )
    parser.add_argument(
        "--include-meta",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Include chapter metadata (default: enabled)",
    )
    args = parser.parse_args()

    try:
        epub_path = generate_epub(
            args.directory,
            args.image_folder,
            args.include_url,
            args.include_meta,
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(f"Created: {epub_path}")


if __name__ == "__main__":
    main()
