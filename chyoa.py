"""read stories and save them"""
#(c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder
import re
import time
import random
import os
import requests
from bs4 import BeautifulSoup
from collections import deque

from story import Story
from chapter import Chapter
from chyoa_html import ChyoaHtml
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

                root_node.new_check_all_chapters(debug, queue)

                copy_css(debug, story.folderpath_story, "style.css")
                print("[saving]")

                self.save_stories(debug, config, story, queue)

                ChyoaHtml.create_map(debug, story, root_node, config)

#                if getattr(config, 'create_epub', False):
#                    print("[Generate EPUB]")
#                    self.save_epub(debug, config, story, root_node)

                filepath = os.path.join(story.folderpath_story, "content.txt")
                if debug:
                    print(f"saving to  {filepath}")
                debug = False
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(f"Story: {story.story_title}\n")
                    for node in queue:
                        if debug:
                            print("-----------------------------------------")
                            print(f"Chapter {node.value.counter}-{node.value.chapter_id}-{node.value.title} => {node.value.url} => {node.value.filename}")
                            if node.value.links:
                                for link in node.value.links:
                                    print(f"  link_text: {link.link_text}")
                                    print(f"  URL: {link.url}")
                                    print(f"  Chapter: {link.chapter.filename}")

                        f.write(f"Chapter: {node.value.title}\n")
                        f.write(f"Filename: {node.value.filename}\n")
                        f.write(f"URL: {node.value.url}\n")
                        f.write(f"headers1: {node.value.header1}\n")
                        f.write(f"headers2: {node.value.header2}\n")
                        f.write(f"Question: {node.value.question}\n")
                        f.write("Links\n")
                        if node.value.links:
                            for link in node.value.links:
                                f.write(f"link_text: {link.link_text}\n")
                                f.write(f"URL: {link.url}\n")
                        if node.value.meta is not None:
                            f.write(f"{node.value.meta.author}\n")
                            f.write(f"{node.value.meta.published_time}\n")
                            f.write(f"{node.value.meta.modified_time}\n")

                        if node.value.soup is not None:
                            f.write(f"Soap: {node.value.soup}\n")
                            f.write(f"Content: {node.value.content}\n")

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

    def _add_epub_chapter(self, book, parent_nav_item, epub_chapters, node):
        """Recursively builds the EPUB structure starting from a root node"""
        current_epub_item = epub_chapters.get(node.value.id)
        if current_epub_item:
            # Check if this node has children
            if len(node.children) > 0:
                # Add it as a section containing its children
                children_nav = []
                for child in node.children:
                    child_nav = self._add_epub_chapter(book, current_epub_item, epub_chapters, child)
                    if child_nav:
                        children_nav.append(child_nav)
                return (current_epub_item, children_nav)
            else:
                return current_epub_item
        return None

