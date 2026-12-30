"""script to scrape one or more stories"""
# (c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder

import sys
import os
import json
import requests
import login
from pathlib import Path
from config import Config
from chyoa import Chyoa

# Call: python src/scraper.py scraper_config.json <url>
def main():
    """main"""
    version = "scraper-chyoa V1.5.1"
    print(f"{version}, MIT-License")

    debug = os.environ.get("DEBUG", False)
    if debug:
        print(f"args: {len(sys.argv)}")
    if len(sys.argv) < 2:
        print("call: python src/scraper.py <config_file> optional: <url>")
        sys.exit(1)

    config_json_file = sys.argv[1]
    url = ""
    if len(sys.argv) == 3:
        url=sys.argv[2]

    # load config and urls from extern json-file
    config_file: dict = load_config_file(config_json_file)
    if not config_file:
        print(f"config-json-file '{config_json_file}' not found or can not loaded!")
        sys.exit(1)
    config: Config = read_config(config_file, version)

    if not config.multiple_pages and not config.whole_story_one_page:
        print("Configuration error: Please set either `multiplepages` or `wholeStoryOnePage` to True")
        sys.exit(1)

    if not config.question_class:
        print("configfile: question_class not found!")
        sys.exit(1)

    if debug:
        print(f"download-folder is: '{config.folderpath_stories}'")
        print(f"content_class {config.content_class} ...")
        print(f"htmltag {config.chapter_htmltag} ...")

    # read url's from config, if one url not in args
    urls = []
    if not url:
        urls = config_file.get("urls")
        if not urls or not isinstance(urls, list):
            print("configfile: no url's define!")
            sys.exit(1)
    if url:
        urls.append(url)

    headers = {
        "User-Agent": config.http_header_user_agent,
        "Referer": config.http_header_referer
    }

    with requests.Session() as session:
        session.headers.update(headers)

        login.login(debug, session, config)

        if debug:
            print(f"urls: {urls}")
        chyoa = Chyoa()
        chyoa.get_stories(debug, session, config, urls)

def load_config_file(config_json_file) -> dict:
    """load config and urls from json-file"""
    if not os.path.exists(config_json_file):
        print(f"config-json-file '{config_json_file}' not found!")
        sys.exit(1)

    try:
        with open(config_json_file, 'r', encoding='utf-8-sig') as f:
            config: dict = json.load(f)
            return config
    except Exception as e:
        print(f"config '{config_json_file}' can not loaded '{e}'")
        sys.exit(1)

def read_config(config_file: dict, version) -> Config:
    if isinstance(config_file, str):
        config_file = json.loads(config_file)
    login_data = config_file.get("login")
    question_class = config_file.get("question_class", "question-content")
    content_class = config_file.get("chapter_class", "chapter-content")
    chapter_htmltag = config_file.get("htmltag", "div")
    project_root = Path(__file__).resolve().parents[1]
    folderpath_stories = config_file.get("folder", str(project_root / "story"))
    multiple_pages = config_file.get("multiple_pages", True)
    whole_story_one_page = config_file.get("whole_story_one_page", True)
    override_html_sites = config_file.get("htmlSiteOverride", False)
    storyname_with_id = config_file.get("storyname_with_id", True)
    show_error_loading_image = config_file.get("show_error_loading_image", True)
    show_skip_loading_image = config_file.get("show_skip_loading_image", True)
    show_skip_ignore_domain_url = config_file.get( "show_skip_ignore_domain_url", True)
    show_chapter_name_loading_story = config_file.get("show_chapter_name_loading_story", False)
    directory_exists_skip_download = config_file.get("directory_exists_skip_download", False)
    waiting_time_between_downloads_of = config_file.get("waiting_time_between_downloads_of", 2)
    waiting_time_between_downloads_until = config_file.get("waiting_time_between_downloads_until", 5)
    ignore_links = config_file.get("ignore_links", [])
    http_download_timeout = config_file.get("http_download_timeout", 30)

    http_header = config_file.get("http_header")
    http_header_user_agent = http_header.get("http_header_user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0")
    http_header_referer = http_header.get("http_header_referer", "https://www.google.com")

    image = config_file.get("image")
    http_img_alt_text = image.get("http_img_alt_text", "Image")
    http_img_alt_text_cover = image.get("http_img_alt_text_cover", "Cover Image")
    foldername_image = image.get("foldername_image", "image")
    connect_always_images = image.get("connect_always_images", False)
    folderpath_images_shadow_copy = image.get("folderpath_images_shadow_copy", "")
    foldername_images_shadow_copy = image.get("foldername_images_shadow_copy", "personal_settings/images")
    connect_invalid_image_empty_image = image.get("connect_invalid_image_empty_image", False)
    empty_image = image.get("empty_image", "empty_image.png")
    create_invalid_image_tags = image.get("create_invalid_image_tags", False)

    images_ignore_domain_url = image.get("images_ignore_domain_url", [])

    personal_settings = config_file.get("personal_settings")
    folderpath_personal_settings = personal_settings.get("folderpath_personal_settings", "")
    foldername_personal_settings = personal_settings.get("foldername_personal_settings", "personal_settings")
    suffix_personal_settings = personal_settings.get("suffix_personal_settings", "mytags")
    create_always_personal_settings_file = personal_settings.get("create_always_personal_settings_file", False)
    personal_settings_default_file = personal_settings.get("default_file", "default")

    epub = config_file.get("epub")
    create_epub = epub.get("create_epub", False)
    image_prefix = epub.get("image_prefix", False)
    include_url_in_epub = config_file.get("include_url_in_epub", True)
    include_meta_in_epub = config_file.get("include_meta_in_epub", True)

    translation = config_file.get("translation")
    translate = translation.get("translate", False)
    translate_language = translation.get("translate_language")
    llm_system = translation.get("llm_system")
    llm_model = translation.get("llm_model")
    llm_question = translation.get("llm_question")
    llm_api = translation.get("llm_api")

    configuration = Config(
        version,
        login_data,
        question_class,
        content_class,
        chapter_htmltag,
        storyname_with_id,
        multiple_pages,
        whole_story_one_page,
        override_html_sites,
        folderpath_stories,
        foldername_image,
        connect_always_images,
        folderpath_images_shadow_copy,
        foldername_images_shadow_copy,
        connect_invalid_image_empty_image,
        empty_image,
        create_invalid_image_tags,
        show_error_loading_image,
        show_skip_loading_image,
        show_skip_ignore_domain_url,
        show_chapter_name_loading_story,
        directory_exists_skip_download,
        waiting_time_between_downloads_of,
        waiting_time_between_downloads_until,
        http_header_user_agent,
        http_header_referer,
        http_download_timeout,
        http_img_alt_text,
        http_img_alt_text_cover,
        images_ignore_domain_url,
        folderpath_personal_settings,
        foldername_personal_settings,
        suffix_personal_settings,
        create_always_personal_settings_file,
        personal_settings_default_file,
        create_epub,
        ignore_links,
        image_prefix,
        include_url_in_epub,
        include_meta_in_epub,
        translate,
        translate_language,
        llm_system,
        llm_model,
        llm_question,
        llm_api)
    return configuration

if __name__ == "__main__":
   main()
