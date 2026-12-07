# (c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder

import os

class Story:
    def __init__(
            self,
            config=None,
            url=None,
            *legacy_args):
        self.config = config
        self.url = url
        self.story_title = ""
        self.story_header1 = ""
        self.story_header2 = ""
        self.follow = True,
        self.redirect = False,
        self.published_time = ""
        self.modified_time = ""
        self.meta = ""
        self.folderpath_story = ""
        self.foldername_story = ""
        self.filename_map = ""
        self.filename_total = ""
        self.personal_settings = None
        self.personal_tags = None
        self.images_replacement_url = ""
        self.foldername_story_with_id = ""
        self.folderpath_image  = ""
        self.folderpath_personal_settings = ""
        self.foldername_images_shadow_copy = ""
        self.chapter_title = ""
        self.filename = ""
        self.parent_filename = ""
        self.parent_id = ""
        self.text = ""
        self.question = ""
        self.startsite = ""
        self.root_chapter = None
        self.story_image = ""
        self.created = ""

    def set_header(self,
                   story_title,
                   story_header1,
                   story_header2):
        self.story_title = story_title
        self.story_header1 = story_header1
        self.story_header2 = story_header2

    def set_personal_settings(self, personal_settings, personal_tags, images_replacement_url):
        self.personal_settings = personal_settings
        self.personal_tags = personal_tags
        self.images_replacement_url = images_replacement_url

    def set(self, story_image=None, filename=None, root_chapter=None, *legacy_args, **legacy_kwargs):
        self.story_image = legacy_kwargs.get("story_image", story_image)
        self.filename = legacy_kwargs.get("filename", filename)
        self.root_chapter = legacy_kwargs.get("root_chapter", root_chapter)
        if legacy_args:
            values = (story_image, filename, root_chapter) + legacy_args
            (
                self.story_image,
                self.chapter_title,
                self.question,
                self.filename,
                self.parent_filename,
                self.parent_id,
                self.startsite,
                self.text,
            ) = values[:8]

    def set_story_foldername(self, url, foldername_story):
        if len(foldername_story) > 100:
            foldername_story = foldername_story[0:100]

        foldername_story = foldername_story.strip("-")
        # Determine the ID of the home page from the URL (the number after the period)
        id_of_startsite = url.split(".")[-1]
        if id_of_startsite:
            foldername_story_with_id = f"{foldername_story}_({id_of_startsite})"
        else:
            foldername_story_with_id = foldername_story

        self.foldername_story_with_id = foldername_story_with_id
        self.filename_map = foldername_story + "-map.html"
        self.filename_total = foldername_story + "-total.html"
        return


    def create_folder(self, foldername_story):
        folderpath_story = os.path.join(self.config.folderpath_stories, foldername_story)
        counter = 1
        while os.path.exists(folderpath_story):
            folderpath_story = f"{folderpath_story}_{counter}"
            counter += 1
        os.makedirs(folderpath_story, exist_ok=True)
        self.folderpath_story = folderpath_story
        self.foldername_story = foldername_story

    def check_folder_if_exists(self, foldername_story):
        folderpath_story = os.path.join(self.config.folderpath_stories, foldername_story)
        return os.path.exists(folderpath_story)

    def create_folder_image(self):
        image_folderpath = os.path.join(self.folderpath_story, self.config.foldername_image)
        os.makedirs(image_folderpath, exist_ok=True)
        self.folderpath_image = image_folderpath

    def create_folder_images_shadow_copy(self):
        foldername_images_shadow_copy = self.config.foldername_images_shadow_copy
        os.makedirs(foldername_images_shadow_copy, exist_ok=True)
        self.foldername_images_shadow_copy = foldername_images_shadow_copy
