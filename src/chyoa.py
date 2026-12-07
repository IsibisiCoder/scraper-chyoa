"""read stories and save them"""
#(c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder
import re
import time
import random
import os
import json
from typing import Any

import requests
from bs4 import BeautifulSoup
from collections import deque

from story import Story
from chapter import Chapter, Links
from chyoa_html import ChyoaHtml
from chyoa_epub import ChyoaEpub
from meta import Meta
from node import Node
from util import get_unique_filename, download_image, save, copy_css
from personal_settings import PersonalSettings
from translate import translate_text

class Chyoa:
    """class chyoa"""
    def get_stories(self, debug, session, config, urls):
        """get all stories defined in urls"""
        print()
        # pylint: disable=W0612
        for idx, url in enumerate(urls, 1):
            try:
                start = time.perf_counter()
                counter = 1

                root_chapter = Chapter(config, url, 1, counter)
                root_node = Node(root_chapter)

                # root chapter
                self.get_chapter_soup(debug, session, config, root_node)
                if root_chapter.soup is None:
                    continue
                self.scrape_content(debug, config, root_chapter)
                self.scape_meta(debug, config, root_node)
                root_chapter.meta.url = url

                # story
                story = Story(config, url)
                story_header1, story_header2, foldername_story = self.scrape_story_headers(debug, root_chapter.soup, config)
                story.set_story_foldername(url, foldername_story)
                story.set_header(story_header2, story_header1, story_header2)
                root_chapter.set_header(story_header1, story_header2)

                # personal settings
                personal_settings = PersonalSettings(debug, config, story)
                personal_tags_of_story, images_replacement_url = personal_settings.read_personal_settings()
                story.set_personal_settings(personal_settings, personal_tags_of_story, images_replacement_url)

                # create folder with modified_time
                folder = story.foldername_story_with_id
                if root_chapter.meta.modified_time_short != '':
                    folder = folder + f'_({root_chapter.meta.modified_time_short})'
                if config.directory_exists_skip_download and story.check_folder_if_exists(folder):
                    print(f"[skip story]    {story.story_title}")
                    continue
                story.create_folder(folder)
                story.create_folder_image()
                story.create_folder_images_shadow_copy()
                if debug:
                    print(f"root.storyFolderpath: {story.folderpath_story}")
                    print(f"root.imageFolderPath: {story.folderpath_image}")

                print(f"[story]         {story.story_title}")
                print(f"[folder]        {story.folderpath_story}")
                #if personal_tags_of_story:
                #    print("[personal]      personal tags found")
                if images_replacement_url:
                    print("[personal]      personal settings - replacement url for images found")
                print(f"[downloading]   {url}")

                #filename = self.create_filename(debug, story.story_header2, story.story_title, config.folderpath_stories)
                #root_chapter.set_filename(filename)
                image_filename, soup = self.scrape_story_cover(debug, config, story, root_chapter.soup)
                self.scrape_images(debug, config, story, root_chapter)

                story.set(
                    story_image = image_filename,
                    filename = "",
                    root_chapter = root_chapter
                )

                queue = deque([root_node])
                queue_to_collect = deque([root_node])
                #self.new_scrape_links(debug, config, soup, chapter_id+1, root_node, queue, queue_to_collect)

                while queue_to_collect:
                    current_node = queue_to_collect.popleft()

                    if current_node is None or current_node.value is None:
                        continue

                    # check content
                    if current_node.value.soup is None and current_node.value.url is not None:
                        # load content of the current node
                        self.get_chapter_soup(debug, session, config, current_node)
                        if current_node.value.soup is not None:
                            self.scrape_content(debug, config, current_node.value)
                            self.scrape_images(debug, config, story, current_node.value)
                            self.scape_meta(debug, config, current_node)

                    if current_node.value.soup is not None:
                        filename = self.create_filename(debug, current_node.value.header1, current_node.value.title, config.folderpath_stories).strip()
                        current_node.value.set_filename(filename)

                        # check links / children
                        if not current_node.value.links_checked:
                            counter = self.scrape_links(debug, config, counter, current_node, queue, queue_to_collect)

                root_node.check_all_chapters(debug, queue)

                project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                copy_css(debug, story.folderpath_story, os.path.join(project_root, "style.css"))
                print("[saving]")

                if config.multiple_pages:
                    self.save_stories(debug, config, story, queue)
                    ChyoaHtml.create_map(debug, story, root_node, config)
                if config.whole_story_one_page:
                    ChyoaHtml.create_total(debug, story, root_node, config)

                if getattr(config, 'create_epub', False):
                    print("[Generate EPUB]")
                    ChyoaEpub.save_epub(debug, config, story, root_node)

                self.save_nodes(debug, queue, story)

                #print(f"Root-ch {root_node.value.chapter_id}-{root_node.value.counter}-{root_node.value.link_text} => {root_node.value.url}")
                #for node in root_node.children:
                #    print(f"Chapter {node.value.chapter_id}-{node.value.counter}-{node.value.link_text} => {node.value.url}")

                end = time.perf_counter()
                duration = end - start
                hours, rest = divmod(duration, 3600)
                minutes, seconds = divmod(rest, 60)

                print(f"[completed]     duration: {int(hours):02d}:{int(minutes):02d}:{seconds:05.2f}\n")

            except requests.RequestException as e:
                print(f"[ERROR]         Error loading {url}: {e}")
        print("[finished]")

    @staticmethod
    def save_nodes(debug: bool | Any, queue: deque[Node], story: Story) -> bool:
        """Save the queue and its node tree as JSON."""
        filepath = os.path.join(story.folderpath_story, "content.json")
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

        with open(filepath, "w", encoding="utf-8") as file:
            json.dump({"format_version": 1, "nodes": nodes}, file, ensure_ascii=False, indent=2)
        return True

    @staticmethod
    def load_nodes(debug: bool | Any, story: Story) -> deque[Node]:
        """Load a saved queue and restore its tree and chapter references."""
        filepath = os.path.join(story.folderpath_story, "content.json")
        if debug:
            print(f"loading from {filepath}")

        with open(filepath, "r", encoding="utf-8") as file:
            saved_data = json.load(file)

        saved_nodes = saved_data["nodes"]
        nodes = []
        for saved_node in saved_nodes:
            chapter_data = saved_node["value"]
            if chapter_data is None:
                node = Node(None)
            else:
                chapter_values = dict(chapter_data)
                soup_html = chapter_values.pop("soup")
                content_html = chapter_values.pop("content")
                content_is_html = chapter_values.pop("content_is_html")
                meta_data = chapter_values.pop("meta")
                links_data = chapter_values.pop("links")

                chapter = Chapter(
                    story.config,
                    chapter_values.get("url"),
                    chapter_values.get("chapter_id"),
                    chapter_values.get("counter"),
                )
                vars(chapter).update(chapter_values)
                chapter.soup = BeautifulSoup(soup_html, "html.parser") if soup_html is not None else None
                chapter.content = (
                    BeautifulSoup(content_html, "html.parser").find()
                    if content_is_html and content_html
                    else content_html
                )
                if meta_data is not None:
                    chapter.meta = Meta(debug)
                    vars(chapter.meta).update(meta_data)
                chapter.links = []
                for link_data in links_data:
                    link = Links(link_data["link_text"], link_data["url"])
                    link.redirect = link_data["redirect"]
                    chapter.links.append(link)
                node = Node(chapter)
            nodes.append(node)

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

    def get_chapter_soup(self, debug, session, config, current_node):
        soup, response_url = self.get_soup(session, config, current_node.value.url)

        if current_node.value.url != response_url:
            if current_node.parent is not None and current_node.parent.value is not None:
                current_node.parent.value.set_redirect(True, current_node.value.url, response_url)
                if debug:
                    print(f"[redirect]      {current_node.value.url} => {response_url}")
            return
        current_node.value.set_soup(soup)
        return

    @staticmethod
    def scrape_content(debug, config, chapter):
        """scrape only the content"""
        content = chapter.soup.find(config.chapter_htmltag, class_=config.content_class)
        if content:
            #chapter.set_content2(content)
            chapter.content = content
            if debug:
                print(f"chapter: {content}")
        return

    def scape_meta(self, debug, config, current_node):
        meta = Meta(debug)
        meta.scrape_meta_properties(current_node.value.soup, config)
        meta.scrape_json(current_node.value.soup, config)

        chapter_title, author, story_header1, story_header2 = self.scrape_chapter_title_story_header(debug, current_node.value.soup, config)
        meta.author = author

        question = self.scrape_question(debug, current_node.value.soup, config)

        current_node.value.set_header(story_header1, story_header2)
        current_node.value.set_title_and_meta(chapter_title, meta)
        current_node.value.set_question(question)
        return

    @staticmethod
    def scrape_links(debug, config, counter, current_node, queue, queue_to_collect):
        chapter_id = current_node.value.chapter_id + 1
        content_navigable_all = current_node.value.soup.find_all(config.chapter_htmltag, class_=config.question_class)
        for c in content_navigable_all:
            for a_tag in c.find_all("a"):
                a_href = a_tag.get("href")
                a_text = a_tag.get_text(strip=True)

                # Filter out links based on config.ignore_links
                check_link_text = False
                if getattr(config, 'ignore_links', None):
                    check_link_text = any(ignore in a_text for ignore in config.ignore_links) or any(ignore in a_href for ignore in config.ignore_links)
                if not check_link_text:
                    if debug:
                        print(f"chapter {counter}-{chapter_id}-{a_text} => {a_href}")
                    counter = counter + 1
                    chapter = Chapter(config, a_href, chapter_id, counter)
                    current_node.value.add_link(a_text, a_href)

                    new_node = Node(chapter)
                    current_node.add_child(new_node)
                    queue.append(new_node)
                    queue_to_collect.append(new_node)

        current_node.value.set_links_checked(True)
        return counter

    @staticmethod
    def save_stories(debug, config, story, queue):
        """save stories"""
        first_page = True
        for node in queue:
            if debug:
                print(f"save Filename {node.value.filename} - {node.value.counter}-{node.value.chapter_id}")
            if node.value.soup is not None:
                html = ChyoaHtml.create_html(config, story, node, first_page)
                save(story.folderpath_story, node.value.filename, node, html, config.override_html_sites)#
                first_page = False

    @staticmethod
    def get_soup(session, config, url):
        # A wait time to prevent the web server from becoming overloaded.
        # Random pauses are inserted between two values to prevent the server from being locked out.
        wait_time = random.uniform(config.waiting_time_between_downloads_of, config.waiting_time_between_downloads_until)
        time.sleep(wait_time)
        try:
            response = session.get(url)
            # If a link in chyao points to a new page, an HTTP redirect (302) is performed.
            # To intercept and evaluate this redirect, the response-url must be returned as well
            response_url = response.url
            #status_code = response.status_code
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            return soup, response_url
        except requests.exceptions.HTTPError as err_http:
            print(f"[ERROR]         HTTP-Error story link: {url}: {err_http}")
        except requests.RequestException as e:
            print(f"[ERROR]         Error loading site {url}: {e}")
        return None, None

    def get_all_links(self, debug, node, level=0):
        if debug:
            print("  " * level + str(node.value.linktext))
            print("  " * level + str(node.value.url))
            print("  " * level + str(node.value.storyTitle))
            print("  " * level + str(node.value.chapter_title))
            print("  " * level + str(node.value.filename))
            #print("  " * level + str(node.value.text))
        for child in node.children:
            if child.value.follow:
                self.get_all_links(debug, child, level + 1)

    @staticmethod
    def scrape_story_headers(debug, soup, config):
        header = soup.find('header', class_='story-header')
        story_header1 = ""
        story_header2 = ""
        if header:
            headerh1 = header.find('h1')
            if headerh1:
                story_header2 = headerh1.get_text(strip=True)
            headerh2 = header.find('h2')
            if headerh2:
                story_header1 = headerh2.get_text(strip=True)

        if config.translate:
            story_header1 = translate_text(config, story_header1)
            story_header2 = translate_text(config, story_header2)

        foldername = re.sub(r'[^a-zA-Z0-9áéíóàèìòîâûêäöüÄÖÜß\s]', "-", story_header2).replace(" ", "_")
        if debug:
            print(f"story_header1: {story_header1}")
            print(f"story_header2: {story_header2}")
            print(f"Folder: {foldername}")
        return story_header1, story_header2, foldername

    @staticmethod
    def scrape_chapter_title_story_header(debug, soup, config):
        """scrape chapter_title_story_header"""
        header = soup.find('header', class_='chapter-header')
        if header:
            h2 = header.find('h2')
            story_header2 = h2.get_text(strip=True)
            h1 = header.find('h1')
            story_header1 = h1.get_text(strip=True)
            if config.translate:
                story_header1 = translate_text(config, story_header1)
                story_header2 = translate_text(config, story_header2)
            if debug:
                print(f"story_header 1: {story_header1}")
                print(f"story_header 2: {story_header2}")
        if not header:
            story_header1 = ""
            story_header2 = ""

        meta_div = soup.find('div', class_='meta')
        if not meta_div:
            return "", "", "", ""
        meta = meta_div.find('p')
        if not meta:
            return "", "", "", ""

        #search by author
        meta_complete = meta.get_text()
        index = meta_complete.find("by ")
        chapter_title = meta_complete[:index].strip()

        a_tag = meta.find('a')
        if a_tag:
            author = a_tag.get_text(strip=True)
        else:
            author = ""
        if debug:
            print(f"author: {author}")

        return chapter_title, author, story_header1, story_header2

    @staticmethod
    def create_filename(debug, title, story_title, folder):
        filename = get_unique_filename(debug, folder, re.sub(r'[^a-zA-Z0-9áéíóàèìòîâûêäöüÄÖÜß\s]', "-", title).replace(" ", "_").replace('"', '_').strip("-"), "html")
        if debug:
            print(f"filename: {filename}")
        return filename

    @staticmethod
    def scrape_question(debug, soup, config):
        """read the question"""
        header = soup.find('header', class_='question-header')
        question = ""
        if header:
            h2 = header.find('h2')
            if h2:
                question = h2.get_text(strip=True)
        if debug:
            print(f"question: {question}")
        if config.translate:
            question = translate_text(config, question)
        return question

    @staticmethod
    def scrape_images(debug, config, story, chapter):
        """scrape images"""
        for img in chapter.content.find_all("img"):
            img_src = img.get("src")
            if img_src:
                if debug:
                    print(f'image-src: {img_src}')
                filename_image = download_image(debug, config, story, img_src)
                if filename_image != "":
                    img["src"] = filename_image
                    img_alt = img.get("alt")
                    if img_alt == "" or img_alt is None:
                        img["alt"] = config.http_img_alt_text
                    if debug:
                        print(f'image-src: {img_src}')
                        print(f'replace with: {filename_image}')
                else:
                    img.decompose()
        return

    @staticmethod
    def scrape_story_cover(debug, config, root_story, soup):
        """scrape cover"""
        filename_image = ""
        cover = soup.find('div', class_='cover')
        if cover:
            img = cover.find('img')
            img_src = img.get("src")
            if img_src:
                if debug:
                    print(f'cover image-src: {img_src}')
                filename_image = download_image(debug, config, root_story, img_src)
                img_alt = img.get("alt")
                if img_alt == "" or img_alt is None:
                    img["alt"] = config.http_img_alt_text_cover
            else:
                img.decompose()
        return filename_image, soup
