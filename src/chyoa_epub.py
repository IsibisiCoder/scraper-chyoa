"""create epub"""
#(c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder

import os
import uuid

from ebooklib import epub


class ChyoaEpub:
    """class chyoa epub"""

    @staticmethod
    def save_epub(debug, config, root_story, root):
        book = epub.EpubBook()
        book.set_identifier(str(uuid.uuid4()))
        story_title = root_story.story_title or root.value.title
        book.set_title(story_title)

        meta = root.value.meta
        lang = getattr(meta, "language_alternate_name", "en") if meta else "en"
        book.set_language(lang or "en")

        if meta and meta.author:
            book.add_author(meta.author)
        if meta and meta.description:
            book.add_metadata("DC", "description", meta.description)
        if meta and meta.published_time_short:
            book.add_metadata("DC", "date", meta.published_time_short)

        story_image = root_story.story_image
        if story_image and os.path.exists(os.path.join(root_story.folderpath_story, story_image)):
            with open(os.path.join(root_story.folderpath_story, story_image), "rb") as image_file:
                book.set_cover(story_image, image_file.read())

        # Traverse in chapter order without recursing through the node tree.
        all_nodes = []
        stack = [(root, 1, 1)]
        visited = set()
        while stack:
            node, level, sibling_index = stack.pop()
            if node is None or node.value is None or id(node) in visited:
                continue
            visited.add(id(node))
            all_nodes.append((node, f"{level}.{sibling_index}"))

            for index in range(len(node.children) - 1, -1, -1):
                child = node.children[index]
                link = node.value.links[index] if index < len(node.value.links) else None
                if child.value is None or child.value.redirect or (link and link.redirect):
                    continue
                stack.append((child, level + 1, index + 1))

        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        style_css_path = os.path.join(project_root, "style-epub.css")
        if os.path.exists(style_css_path):
            with open(style_css_path, "r", encoding="utf-8") as css_file:
                css_content = css_file.read()
        else:
            css_content = """body { font-family: Arial, sans-serif; }
                             img { max-width: 100%; height: auto; }
                             .chapter-header { text-align: center; }"""

        default_css = epub.EpubItem(
            uid="style_nav",
            file_name="style/style-epub.css",
            media_type="text/css",
            content=css_content,
        )
        book.add_item(default_css)

        epub_chapters = {}
        chapter_filenames = {}
        for index, (node, toc_number) in enumerate(all_nodes, 1):
            chapter = node.value
            chapter_title = chapter.header1 or chapter.title or story_title
            filename = f"chapter_{index}.xhtml"
            epub_chapter = epub.EpubHtml(
                title=f"{toc_number} {chapter_title}",
                file_name=filename,
                lang=lang or "en",
            )
            epub_chapter.add_item(default_css)
            book.add_item(epub_chapter)
            epub_chapters[id(node)] = epub_chapter
            chapter_filenames[id(chapter)] = filename

        for node, _ in all_nodes:
            chapter = node.value
            epub_chapter = epub_chapters[id(node)]
            chapter_title = chapter.title or ""
            chapter_header = chapter.header1 or ""
            chapter_html = ""
            if chapter_header and chapter_title:
                if chapter_header.strip() != chapter_title.strip():
                    chapter_html += f"<h1>{chapter_header}</h1><h2>{chapter_title}</h2>"
                else:
                    chapter_html += f"<h1>{chapter_title}</h1>"
            elif chapter_header:
                chapter_html += f"<h1>{chapter_header}</h1>"
            elif chapter_title:
                chapter_html += f"<h1>{chapter_title}</h1>"

            if getattr(config, "include_meta_in_epub", False) and chapter.meta:
                meta_html = ""
                if chapter.meta.author:
                    meta_html += f"<b>Author:</b> {chapter.meta.author}<br/>"
                if chapter.meta.published_time_short:
                    meta_html += f"<b>Created:</b> {chapter.meta.published_time_short}<br/>"
                if chapter.meta.modified_time_short:
                    meta_html += f"<b>Modified:</b> {chapter.meta.modified_time_short}<br/>"
                if meta_html:
                    chapter_html += f'<p style="font-size: small; color: #666;">{meta_html}</p>'

            if chapter.content is not None:
                chapter_html += str(chapter.content)

            child_links = []
            for index, link in enumerate(chapter.links):
                child = node.children[index] if index < len(node.children) else None
                target = link.chapter
                href = chapter_filenames.get(id(target)) if target is not None else None
                if href is None and child is not None and not link.redirect:
                    href = chapter_filenames.get(id(child.value))
                if href is None:
                    href = link.url

                target_title = ""
                if target is not None:
                    target_title = target.header1 or target.title
                if not target_title and child is not None and child.value is not None:
                    target_title = child.value.header1 or child.value.title
                link_title = link.link_text or target_title or "Next Chapter"
                child_links.append(f'<li><a href="{href}">{link_title}</a></li>')

            if not chapter.links:
                for child in node.children:
                    if child.value is None or child.value.redirect:
                        continue
                    href = chapter_filenames.get(id(child.value))
                    if href:
                        title = child.value.header1 or child.value.title or "Next Chapter"
                        child_links.append(f'<li><a href="{href}">{title}</a></li>')

            if child_links:
                chapter_html += "<h3>What's Next:</h3><ul>" + "".join(child_links) + "</ul>"
            elif not chapter.links:
                chapter_html += "<p><em>This path ends here.</em></p>"

            if getattr(config, "include_url_in_epub", False) and chapter.url:
                chapter_html += f'<br/><p><a href="{chapter.url}">Original Chapter URL</a></p>'

            epub_chapter.content = (
                '<html><head><link href="style/style-epub.css" rel="stylesheet" '
                f'type="text/css"/></head><body>{chapter_html}</body></html>'
            )

        image_foldername = config.foldername_image
        image_dir = root_story.folderpath_image
        if os.path.exists(image_dir):
            for img_name in os.listdir(image_dir):
                relative_img_path = os.path.join(image_foldername, img_name)
                if story_image and relative_img_path == story_image:
                    continue

                img_path = os.path.join(image_dir, img_name)
                if not os.path.isfile(img_path):
                    continue
                with open(img_path, "rb") as image_file:
                    img_content = image_file.read()

                media_type = "image/jpeg"
                if img_name.lower().endswith(".png"):
                    media_type = "image/png"
                elif img_name.lower().endswith(".gif"):
                    media_type = "image/gif"
                elif img_name.lower().endswith(".webp"):
                    media_type = "image/webp"

                book.add_item(
                    epub.EpubItem(
                        uid=img_name,
                        file_name=f"{image_foldername}/{img_name}",
                        media_type=media_type,
                        content=img_content,
                    )
                )

        book.toc = tuple(epub_chapters.values())
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())
        book.spine = ["nav"] + list(epub_chapters.values())

        safe_title = "".join(
            character for character in story_title
            if character.isalpha() or character.isdigit() or character == " "
        ).rstrip()
        safe_title = safe_title.replace(" ", "_") or "story"
        epub_filename = os.path.join(root_story.folderpath_story, f"{safe_title}.epub")
        epub.write_epub(epub_filename, book, {})
        return epub_filename
