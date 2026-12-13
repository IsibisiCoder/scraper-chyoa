"""create html sites"""
#(c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder
from datetime import datetime
import time

from chapter import Links
from node import Node
from util import save

class ChyoaHtml:
    """class ChyoaHtml"""

    @staticmethod
    def create_html(config, story, node, first_page=False):
        htmltext = []
        htmltext = ChyoaHtml._create_html_head(config, htmltext, story, node, first_page)
        htmltext = ChyoaHtml._create_javascript(htmltext)
        htmltext = ChyoaHtml._create_html_body(config, story, htmltext, node, first_page)
        htmltext.append("</body></html>")
        return htmltext

    @staticmethod
    def _create_html_head(config, htmltext, story, node, first_page=False):
        """create html body with title"""
        htmltext.append("<!DOCTYPE html>\n")
        htmltext.append(f'<html><head><meta charset="utf-8"><meta name="generator" content="{config.version}">\n')
        if first_page:
            htmltext.append(f"<title>{story.story_title}</title>\n")
        else:
            htmltext.append(f"<title>{node.value.title} - {node.value.header2}</title>\n")
        htmltext.append('<link rel="stylesheet" href="style.css">\n')
        htmltext.append("</head><body>\n")
        if first_page:
            if story.story_image:
                htmltext.append(f'<div class="cover"><img src="{story.story_image}" alt="Image of {story.story_title}" /></div>\n')
            if story.story_title:
                htmltext.append(f'<h1 class="storytitle">{story.story_title}</h1>\n')
        return htmltext

    @staticmethod
    def _create_html_body(config, story, htmltext, node, first_page=False, total=False):
        """get html content of one chapter"""
        if first_page:
            htmltext = ChyoaHtml._create_meta(htmltext, story, node, config)

        htmltext.append('\n<aside><div class="description">')
        if not first_page and not total:
            htmltext.append(f'<div class="storytitleshort"><b>| Story: {story.story_title}</b></div>\n')
        htmltext = ChyoaHtml._create_description_chapter_body(htmltext, node)
        if first_page:
            htmltext = ChyoaHtml._create_description_story_body(htmltext, node, config)
            htmltext = ChyoaHtml._create_personal_tags_story_body(htmltext, story, node)
        htmltext.append('</div></aside>\n')

        anchor_id = node.value.counter if total else node.value.chapter_id
        htmltext.append(f'<p id={anchor_id} class="storyheader2">')
        if node.value.header2 and node.value.header2.strip():
            htmltext.append(f'{node.value.header2}')
        htmltext.append('</p>')
        if node.value.header1 and node.value.header1.strip():
            htmltext.append(f'<div class="storyheader1">{node.value.header1}</div>')

        htmltext.append(f'<div class="chapterheader">{node.value.title.strip()}')
        if node.value.meta.author.strip():
            htmltext.append(f" by {node.value.meta.author}")
            if node.value.meta.published_time_short != "" or node.value.meta.modified_time_short != "":
                htmltext.append('<span class="publisheddate">')
                published_time = ""
                if node.value.meta.published_time_short != "":
                    published_time = f" created on {node.value.meta.published_time_short}"
                if node.value.meta.published_time_short != "" and node.value.meta.modified_time_short != "":
                    published_time = f"{published_time}, "
                if node.value.meta.modified_time_short != "":
                    published_time = f"{published_time}updated on {node.value.meta.modified_time_short}"
                htmltext.append(published_time)
                htmltext.append('</span>')
        htmltext.append("</div>")

        htmltext.append('<hr>')
        htmltext.append(f'<section>{node.value.content}</section>')
        htmltext.append('<hr>')
        htmltext.append(f'<div class="question-header">{node.value.question}</div>')
        htmltext.append('<div class="question-content">')
        for links in node.value.links:
            chp = links.chapter
            fn = ""
            if total:
                target_counter = getattr(chp, "counter", None)
                fn = f"#{target_counter}" if target_counter is not None else "#"
                htmltext.append(f'<div class="list-item"><a href="{fn}" class="anker-text">{links.link_text}</a></div>')
            else:
                if chp is not None:
                    fn = links.chapter.filename
                htmltext.append(f'<div class="list-item anker-text"><a href="{fn}">{links.link_text}</a></div>')
        htmltext.append('<br><hr>')
        if node.parent is not None and node.parent.value is not None:
            if total:
                previous_href = f"#{node.parent.value.counter}"
            elif node.parent.value.filename is not None:
                previous_href = node.parent.value.filename
            else:
                previous_href = ""
            if total or node.parent.value.filename is not None:
                htmltext.append(f'<div class="list-item-previous"><a href="{previous_href}" class="anker-text-map-start">Previous Chapter</a></div>')

        start_href = "#" if total else story.root_chapter.filename
        htmltext.append(f'<div class="list-item-previous"><a href="{start_href}" class="anker-text-map-start">Start Over</a></div>')
        if not total and story.filename_map:
            htmltext.append(f'<div class="list-item-previous"><a href="{story.filename_map}" class="anker-text-map-start">Map</a></div>')
        htmltext.append("</div>\n")
        return htmltext

    @staticmethod
    def create_map(debug, story, node, config):
        htmltext = []
        if debug:
            print(f"Map-filename: {story.filename_map}")
            print(f"Map-foldername: {story.folderpath_story}")
        htmltext = ChyoaHtml._create_map_head(htmltext, story)
        if story.story_title:
            htmltext.append(f'<h1 class="storytitle">Story: {story.story_title}</h1>')
        htmltext = ChyoaHtml._create_map_body(debug, htmltext, story, node, config)
        htmltext.append("</body></html>")
        save(story.folderpath_story, story.filename_map, node, htmltext, config.override_html_sites)

    @staticmethod
    def create_total(debug, story, root_node, config):
        """Save all downloaded chapters in one HTML page with internal links."""
        htmltext = []
        htmltext = ChyoaHtml._create_html_head(config, htmltext, story, root_node, True)
        htmltext = ChyoaHtml._create_javascript(htmltext)
        htmltext = ChyoaHtml._create_map_body(
            debug, htmltext, story, root_node, config, anchor_links=True
        )

        for node in ChyoaHtml._iter_total_chapters(root_node):
            htmltext = ChyoaHtml._create_html_body(
                config, story, htmltext, node, total=True
            )
            htmltext.append('<hr>')

        htmltext.append("</body></html>")
        save(
            story.folderpath_story,
            story.filename_total,
            root_node,
            htmltext,
            config.override_html_sites,
        )

    @staticmethod
    def _iter_total_chapters(root_node):
        """Yield chapters in map order, skipping redirects and duplicate chapters."""
        stack: list[tuple[Node, Links | None]] = [(root_node, None)]
        seen_chapters = set()

        while stack:
            current_node, source_link = stack.pop()
            if source_link is not None and source_link.redirect:
                continue
            if current_node.value is None or getattr(current_node.value, "redirect", False):
                continue

            counter = getattr(current_node.value, "counter", None)
            chapter_key = counter if counter is not None else id(current_node.value)
            if getattr(current_node.value, "soup", None) is not None and chapter_key not in seen_chapters:
                seen_chapters.add(chapter_key)
                yield current_node

            links = getattr(current_node.value, "links", [])
            for index in range(len(current_node.children) - 1, -1, -1):
                source_link = links[index] if index < len(links) else None
                stack.append((current_node.children[index], source_link))

    @staticmethod
    def _create_map_body(debug, htmltext, story, node, config, anchor_links=False):
        htmltext.append('\n<div class="description">')
        htmltext = ChyoaHtml._create_description_chapter_body(htmltext, node)
        htmltext = ChyoaHtml._create_description_story_body(htmltext, node, config)
        htmltext = ChyoaHtml._create_personal_tags_story_body(htmltext, story, node)
        htmltext.append('</div>\n')

        htmltext.append('<hr>')
        htmltext.append('<div class="toggleButton"><button id="toggleAll">Expand all</button></div>')
        style = "margin-left: 30px;"
        htmltext.append(f'<div class="map" style="{style}">')
        htmltext = ChyoaHtml._create_map_links(
            debug, node, htmltext, True, anchor_links=anchor_links
        )
        htmltext.append('</div>')
        return htmltext

    @staticmethod
    def _create_map_head(htmltext, story):
        htmltext.append("<!DOCTYPE html>")
        htmltext.append("<html><head><meta charset='utf-8'>")
        htmltext.append(f"<title>{story.story_title}</title>")
        htmltext.append('<link rel="stylesheet" href="style.css">')
        htmltext = ChyoaHtml._create_javascript(htmltext)
        htmltext.append('</head><body>')
        return htmltext

    @staticmethod
    def _create_map_links(debug, node, htmltext, follow, level=0, anchor_links=False):
        """create links"""
        stack: list[tuple[bool, Node, bool, Links | None]] = [(False, node, follow, None)]
        while stack:
            closing, current_node, current_follow, source_link = stack.pop()
            if closing:
                htmltext.append('</div>')
                continue

            htmltext.append('<div class="node">')
            stack.append((True, current_node, False, None))

            linktext = current_node.value.header1
            if not linktext:
                linktext = current_node.value.title
            href = current_node.value.filename
            chapter_title = current_node.value.title + " - " + linktext
            if source_link is not None:
                if source_link.redirect:
                    target = source_link.chapter
                    href = getattr(target, "filename", "") or source_link.url
                    chapter_title = source_link.link_text
                elif not current_node.value.title:
                    linktext = source_link.link_text
                    chapter_title = linktext

            if anchor_links:
                target = (
                    source_link.chapter
                    if source_link is not None and source_link.redirect
                    else current_node.value
                )
                target_id = getattr(target, "counter", None)
                href = f"#{target_id}" if target_id is not None else "#"

            additional_text = ""
            if current_node.value.meta:
                if current_node.value.meta.author:
                    additional_text = additional_text + f'<span class="author-link">by {current_node.value.meta.author}</span>'
                if current_node.value.meta.published_time_short or current_node.value.meta.modified_time_short:
                    published_time = '<span class="publisheddate-link">'
                    if current_node.value.meta.published_time_short:
                        published_time = f"{published_time} (created on {current_node.value.meta.published_time_short}"
                    if current_node.value.meta.published_time_short and current_node.value.meta.modified_time_short:
                        published_time = f"{published_time},   "
                    if current_node.value.meta.modified_time_short:
                        published_time = f"{time}updated on {current_node.value.meta.published_time_short}"
                    published_time = published_time + '</span>'

            children = current_node.children if current_follow and not (
                source_link is not None and source_link.redirect
            ) else []
            childrenlen = len(children)
            htmltext = ChyoaHtml._create_button(
                htmltext,
                href,
                current_node.value.chapter_id,
                chapter_title,
                additional_text,
                childrenlen > 0,
            )
            if childrenlen > 0:
                style = "margin-left: 30px;"
                htmltext.append(f'<div class="children" style="{style}">')
                stack.append((True, current_node, False, None))
                for index in range(len(children) - 1, -1, -1):
                    child = children[index]
                    child_link = (
                        current_node.value.links[index]
                        if index < len(current_node.value.links)
                        else None
                    )
                    child_follow = not child.value.redirect
                    if child_link is not None:
                        child_follow = child_follow and not child_link.redirect
                    stack.append((False, child, child_follow, child_link))
        return htmltext

    @staticmethod
    def _create_button(htmltext, url, story_id, linktext, additional_text, show_button):
        """create toogle button"""
        htmltext.append('<div class="item">')
        if show_button:
            htmltext.append('<button class="toggle"> ▶ </button>')
            #htmltext.append(f'<button class="toggle"> ▼ </button>')
        else:
            htmltext.append('<span class="withoutbutton"> </span>')
        #if multiple_pages:
        htmltext.append(f'<a href="{url}">{linktext}</a> {additional_text}')
        #else:
        #    htmltext.append(f'<a href="#{story_id}">{linktext}</a> {additional_text}')
        htmltext.append('</div>')
        return htmltext

    @staticmethod
    def _create_personal_tags_story_body(htmltext, story, node):
        if story.personal_tags:
            htmltext.append('<div class="personal-tags">')
            for key, value in story.personal_tags.items():
                if not value:
                    continue
                htmltext.append(f'| <b>{key}</b>: {value} ')
            htmltext.append('</div>')
        return htmltext

    @staticmethod
    def _create_meta(htmltext, story, node, config):
        """create meta-tags of one chapter"""
        htmltext.append(f'\n<meta name="story" content="{story.story_title}">\n')
        htmltext.append(f'<meta name="title" content="{node.value.title}">\n')
        htmltext.append(f'<meta name="author" content="{node.value.meta.author}">\n')
        htmltext.append(f'<meta name="language" content="{node.value.meta.language}">\n')
        if node.value.meta.tag.strip():
            htmltext.append(f'<meta name="tag" content="{node.value.meta.tag}">\n')
        if node.value.meta.category.strip():
            htmltext.append(f'<meta name="category" content="{node.value.meta.category}">\n')
        if node.value.meta.published_time_short.strip():
            htmltext.append(f'<meta name="published_time" content="{node.value.meta.published_time_short}">\n')
        if node.value.meta.modified_time_short.strip():
            htmltext.append(f'<meta name="modified_time" content="{node.value.meta.modified_time_short}">\n')
        htmltext.append(f'<meta name="likes" content="{node.value.meta.likes}">\n')
        htmltext.append(f'<meta name="views" content="{node.value.meta.views}">\n')
        htmltext.append(f'<meta name="scraper_date" content="{datetime.now().strftime('%Y-%m-%d')}">\n')

        if story.personal_tags:
            for key, value in story.personal_tags.items():
                if not value:
                    continue
                personal_tag_value = value.replace("<br>", "").replace("<b>", "").replace("</b>", "").replace("<i>",
                                                                                                              "").replace(
                    "</i>", "").replace("<u>", "").replace("</u>", "")
                htmltext.append(f'<meta name="{key}" content="{personal_tag_value}">\n')

        return htmltext

    @staticmethod
    def _create_javascript(htmltext):
        """create the javascript"""
        htmltext.append('\n<script>')
        htmltext.append('document.addEventListener("DOMContentLoaded", function () {')
        htmltext.append('    const storageKey = "chyoa-scraper-" + document.title;')
        htmltext.append('    const toggles = document.querySelectorAll(".toggle");')
        htmltext.append('    const toggleAllBtn = document.getElementById("toggleAll");')
        htmltext.append('    const childrenLists = document.querySelectorAll(".children");')
        htmltext.append('    let allOpen = sessionStorage.getItem(storageKey) === true;')
        htmltext.append('    toggles.forEach(btn => {')
        htmltext.append('        btn.addEventListener("click", function () {')
        htmltext.append('            const children = this.closest(".node").querySelector(":scope > .children");')
        htmltext.append('            if (!children) return;')
        htmltext.append('            const isOpen = children.classList.toggle("open");')
        htmltext.append('            updateArrow(this, isOpen);')
        htmltext.append('        });')
        htmltext.append('    });')
        htmltext.append('    toggleAllBtn.addEventListener("click", function () {')
        htmltext.append('        allOpen = !allOpen;')
        htmltext.append('        childrenLists.forEach(children => {')
        htmltext.append('            children.classList.toggle("open", allOpen);')
        htmltext.append('        });')
        htmltext.append('        toggles.forEach(btn => {')
        htmltext.append('            updateArrow(btn, allOpen);')
        htmltext.append('        });')
        htmltext.append('        this.textContent = allOpen ? "Collapse all" : "Expand all";')
        htmltext.append('        sessionStorage.setItem(storageKey, allOpen);')
        htmltext.append('    });')
        htmltext.append('    function updateArrow(button, isOpen) {')
        htmltext.append('        button.textContent = isOpen')
        htmltext.append('            ? button.textContent.replace("▶", "▼")')
        htmltext.append('            : button.textContent.replace("▼", "▶");')
        htmltext.append('    }')
        htmltext.append('    toggleAllBtn.click(); ')
        htmltext.append('});')
        htmltext.append('</script>\n\n')
        return htmltext

    @staticmethod
    def _create_description_story_body(htmltext, node, config):
        if node.value.meta.description:
            htmltext.append(f'<div>| <b>Description</b>: {node.value.meta.description}</div>')
        properties = "<div>"
        if node.value.meta.category:
            properties = properties + f'| <b>Category</b>: {node.value.meta.category} '
        if node.value.meta.pov:
            properties = properties + f'| <b>Pov</b>: {node.value.meta.pov} '
        if node.value.meta.language:
            properties = properties + f'| <b>Language</b>: {node.value.meta.language} '
        if config.translate:
            if node.value.meta.translate_from:
                properties = properties + f'| <b>translate from</b>: {node.value.meta.translate_from} '
                if node.value.meta.translate_with:
                    properties = properties + f'; {node.value.meta.translate_with} '
        if node.value.meta.url:
            properties = properties + f'| <b>Url</b>: <a href="{node.value.meta.url}" target="_blank">{node.value.meta.url}</a> '
        properties = properties + "</div>"
        htmltext.append(properties)

        return htmltext

    @staticmethod
    def _create_description_chapter_body(htmltext, node):
        if node.value.meta.author:
            htmltext.append(f'| <b>Author</b>: {node.value.meta.author} ')
        if node.value.meta.published_time_short:
            htmltext.append(f'| <b>Created</b>: {node.value.meta.published_time_short} ')
        if node.value.meta.modified_time_short:
            htmltext.append(f'| <b>Modified</b>: {node.value.meta.modified_time_short} ')
        if node.value.meta.likes:
            htmltext.append(f'| <b>Likes</b>: {node.value.meta.likes} ')
        if node.value.meta.views:
            htmltext.append(f'| <b>Views</b>: {node.value.meta.views} ')
        if node.value.meta.tag:
            htmltext.append(f'<div class="tag">| <b>Tags</b>: {node.value.meta.tag}</div>\n')

        return htmltext
