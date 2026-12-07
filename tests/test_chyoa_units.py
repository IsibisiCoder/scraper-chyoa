from collections import deque
from types import SimpleNamespace

import requests
from bs4 import BeautifulSoup

from chyoa import Chyoa
from node import Node
from chapter import Chapter


def test_scrape_content_headers_question_and_links():
    config = SimpleNamespace(
        chapter_htmltag="div",
        content_class="chapter-content",
        question_class="question-content",
        ignore_links=["ignore"],
        translate=False,
    )
    soup = BeautifulSoup(
        """
        <header class="story-header"><h1>Story Title</h1><h2>Subtitle</h2></header>
        <header class="chapter-header"><h2>Story Header 2</h2><h1>Story Header 1</h1></header>
        <div class="meta"><p>Chapter One by <a>Author</a></p></div>
        <header class="question-header"><h2>Choose next</h2></header>
        <div class="chapter-content"><p>Body</p></div>
        <div class="question-content"><a href="/keep">Keep</a><a href="/ignore">Ignore</a></div>
        """,
        "html.parser",
    )

    chapter = Chapter(config, "/root", 1, 1)
    chapter.soup = soup
    Chyoa.scrape_content(False, config, chapter)
    assert chapter.content.get_text(strip=True) == "Body"

    headers = Chyoa.scrape_story_headers(False, soup, config)
    assert headers == ("Subtitle", "Story Title", "Story_Title")

    chapter_headers = Chyoa.scrape_chapter_title_story_header(False, soup, config)
    assert chapter_headers == ("Chapter One", "Author", "Story Header 1", "Story Header 2")
    assert Chyoa.scrape_question(False, soup, config) == "Choose next"

    root = Node(chapter)
    queue = deque([root])
    collect = deque([root])
    assert Chyoa.scrape_links(False, config, 1, root, queue, collect) == 2
    assert len(root.children) == 1
    assert root.children[0].value.url == "/keep"


def test_get_soup_success_and_http_error(monkeypatch):
    config = SimpleNamespace(waiting_time_between_downloads_of=0,
                             waiting_time_between_downloads_until=0)

    class Response:
        url = "https://example.test/final"
        text = "<html><body>OK</body></html>"

        def raise_for_status(self):
            return None

    class Session:
        def get(self, url):
            return Response()

    soup, url = Chyoa.get_soup(Session(), config, "https://example.test/start")
    assert soup.body.get_text() == "OK"
    assert url == "https://example.test/final"

    class ErrorResponse(Response):
        def raise_for_status(self):
            raise requests.exceptions.HTTPError("bad status")

    class ErrorSession:
        def get(self, url):
            return ErrorResponse()

    assert Chyoa.get_soup(ErrorSession(), config, "/bad") == (None, None)


def test_create_filename_sanitizes_name(tmp_path):
    filename = Chyoa.create_filename(False, '  Chapter / "One"  ', "Story", str(tmp_path))
    assert filename.endswith(".html")
    assert "/" not in filename
    assert '"' not in filename


def test_scrape_images_and_story_cover(monkeypatch):
    config = SimpleNamespace(http_img_alt_text="Image", http_img_alt_text_cover="Cover")
    story = SimpleNamespace()

    monkeypatch.setattr("chyoa.download_image", lambda debug, config, story, url: f"local-{url.split('/')[-1]}")

    soup = BeautifulSoup(
        '<div class="cover"><img src="/cover.jpg"></div><div><img src="/body.png"></div>',
        "html.parser",
    )
    chapter = SimpleNamespace(content=soup)
    Chyoa.scrape_images(False, config, story, chapter)
    assert soup.find("img", src="local-cover.jpg") is not None
    assert soup.find("img", src="local-body.png") is not None

    cover_soup = BeautifulSoup(
        '<div class="cover"><img src="/cover.jpg"></div>',
        "html.parser",
    )
    filename, returned_soup = Chyoa.scrape_story_cover(False, config, story, cover_soup)
    assert filename == "local-cover.jpg"
    assert returned_soup is cover_soup
    assert cover_soup.find("img", src="/cover.jpg").get("alt") == "Cover"
