# (c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder
from enum import StrEnum

class Llm_system(StrEnum):
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value.lower() in (item.value.lower() for item in cls)

    @classmethod
    def from_string(cls, value: str):
        for item in cls:
            if item.value.lower() == value.lower():
                return item
        raise ValueError(f"'{value}' is not a valid value for {cls.__name__}")


class Config:
    def __init__(
            self,
            version,
            login,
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
            create_epub=False,
            ignore_links=None,
            image_prefix=False,
            include_url_in_epub=True,
            include_meta_in_epub=True,
            translate=False,
            translate_language="",
            llm_system = Llm_system.OLLAMA,
            llm_model = "",
            llm_question = "",
            llm_api = ""):
        self.version = version
        self.login = login
        self.question_class = question_class
        self.content_class = content_class
        self.chapter_htmltag = chapter_htmltag
        self.multiple_pages = multiple_pages
        self.whole_story_one_page = whole_story_one_page
        self.override_html_sites = override_html_sites
        self.storyname_with_id = storyname_with_id

        # Foldername and path
        self.folderpath_stories = folderpath_stories
        self.foldername_image = foldername_image
        self.folderpath_images_shadow_copy = folderpath_images_shadow_copy
        self.foldername_images_shadow_copy = foldername_images_shadow_copy
        if self.foldername_images_shadow_copy:
            if not self.foldername_images_shadow_copy.endswith("/"):
                self.foldername_images_shadow_copy += "/"

        self.path_images_shadow_copy = ""
        if self.folderpath_images_shadow_copy:
            if not self.folderpath_images_shadow_copy.endswith("/"):
                self.folderpath_images_shadow_copy += "/"
        self.path_images_shadow_copy = f"{self.folderpath_images_shadow_copy}{self.foldername_images_shadow_copy}"

        self.foldername_story_with_id = ""
        self.show_error_loading_image = show_error_loading_image
        self.show_skip_loading_image = show_skip_loading_image
        self.show_skip_ignore_domain_url = show_skip_ignore_domain_url
        self.show_chapter_name_loading_story = show_chapter_name_loading_story
        # Images
        self.create_invalid_image_tags = create_invalid_image_tags
        self.connect_invalid_image_empty_image = connect_invalid_image_empty_image
        self.connect_always_images = connect_always_images
        self.empty_image = empty_image

        self.create_epub = create_epub
        self.ignore_links = ignore_links if ignore_links is not None else []
        self.image_prefix = image_prefix
        self.include_url_in_epub = include_url_in_epub
        self.include_meta_in_epub = include_meta_in_epub
        self.directory_exists_skip_download = directory_exists_skip_download

        # personal tags
        self.folderpath_personal_settings = folderpath_personal_settings
        self.foldername_personal_settings = foldername_personal_settings
        self.path_personal_settings = ""

        if self.folderpath_personal_settings:
            self.path_personal_settings = f"{self.folderpath_personal_settings}"
            if not self.path_personal_settings.endswith("/"):
                self.path_personal_settings += "/"
        self.path_personal_settings = f"{self.path_personal_settings}{self.foldername_personal_settings}/"

        self.suffix_personal_settings = suffix_personal_settings
        self.create_always_personal_settings_file = create_always_personal_settings_file
        self.personal_settings_default_file = personal_settings_default_file

        self.waiting_time_between_downloads_of = waiting_time_between_downloads_of
        self.waiting_time_between_downloads_until = waiting_time_between_downloads_until
        self.images_ignore_domain_url = images_ignore_domain_url

        # http headers and images
        self.http_header_user_agent = http_header_user_agent
        self.http_header_referer = http_header_referer
        self.http_download_timeout = http_download_timeout
        self.http_img_alt_text = http_img_alt_text
        self.http_img_alt_text_cover = http_img_alt_text_cover

        # translate
        self.translate = translate
        self.translate_language = translate_language
        self.llm_model = llm_model
        self.llm_question = llm_question
        self.llm_api = llm_api

        try:
            self.llm_system = Llm_system.from_string(llm_system) if llm_system else None
        except ValueError as e:
            self.llm_system = Llm_system.OLLAMA

def foldername_story_with_id(self, foldername_story_with_id):
    self.foldername_story_with_id = foldername_story_with_id