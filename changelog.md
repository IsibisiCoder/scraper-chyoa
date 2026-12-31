# Changelog

## [Unreleased]

## [1.5.2] - 2026-12-31
Fixed:   An incorrect URI was written to `personalsettings` when the `folderpath_images_shadow_copy` configuration was set.  
Changed: CSS files have been moved to the src folder.  

## [1.5.1] - 2026-12-30
Added:   Retry mechanism for downloading stories
Added:   New configuration entry `show_skip_ignore_domain_url` to specify whether skipped image URLs should be displayed (default=false)  
Added:   New configuration entry `folderpath_images_shadow_copy` to specify the root path of the image shadow folder. Default is empty.  
Added:   New configuration entry `folderpath_personal_settings` to specify the root path of personal settings-folder. Default is empty.  
Added:   The start date and time of the download are displayed
Fixed:   The story could not be loaded if the first chapter was redirected (redirect URL). Loading was skipped without a comment.  
Fixed:   Multiple hyphens in image filenames are combined into a single hyphen.  
Fixed:   Underscores in image filenames are preserved

## [1.5.0] - 2026-12-13
Added:   New parameter `http_download_timeout`
Added:   A JSON file named `content.json`, which contains all the raw data, is created in the stories folder. Using the new scripts `tools/create-epub.py` and `tools/create-html-totalfile.py`, along with the `content.json` file, you can generate an EPUB or `-total.html` file at a later time.  
Fixed:   Chapter reading has been switched from recursive to linear processing. Very large stories are now loaded without error messages.  
Changed: Retry mechanism built in for loading images  
Changed: The `recursivelimit` parameter is obsolete and has been removed  
Changed: New folders named “src” and “tests” have been added. Therefore, the file path has changed to src/scraper.py  
Changed: Redesign of the source code and creation of new unit tests  


## [1.4.1] - 2026-11-21
Fixed:   [Issue 6](https://github.com/IsibisiCoder/scraper-chyoa/issues/6): The website has switched to a revised and significantly stricter registration policy. The login has been updated and is now working again.


## [1.4.0] - 2026-11-08

Added:   Images that cannot be loaded, or that are replaced with "" in the replacement list, can now be replaced with a link to a blank image instead.  
Added:   New script to update personal tags (tools/update-html-meta.py)   
Fixed:   author and filename has been corrected (html tag had changed)
Fixed:   Error when trying to access a non-existent directory
Fixed:   css delete list-item.hover  
Fixed:   Incorrect suffix for images if the filename already exists  
Fixed:   Error in the JSON script within the HTML (e.g., incorrect backslash)  
Fixed:   The file name of an image is truncated to 200 characters  
Changed: Attention: Many configuration values in scraper-config.json have been reorganized. Please check and update your configuration values.  
Changed: some default-values in the `scraper_config_sample.json` have been changed.  
Changed:   The script now works with Python 3.15

## [1.3.0] - 2026-08-13

Added:   Export the full story as an EPUB e-book
Added:   You can define custom properties for the story, which are then added to the HTML file when the story is retrieved
Added:   Image URLs that no longer exist can be globally excluded from downloads
Added:   Image URLs that no longer exist can be replaced with local images on a per-story basis
Added:   http_header (user_agent and referer) can be set
Added:   If an image does not have an alt tag, it can be assigned a defined text (for screen readers)
Fixed:   'Customize choices' was added to ignore_links in the configuration
Fixed:   The console output for progress has been revised
Changed: There are many new configuration entries; please compare your scraper_config.json file with the scraper_config_sample.json file
Changed: Design: The CSS style sheet has been revised
Changed:   The structure of the story folder has changed; underscores are used to improve readability: My_Story_(1234)_(2026-01-10)

## [1.2.0] - 2026-07-20

Added:   check if directory exists and determine, based on the configuration, whether the story should be downloaded again
Added:   design revision
Added:   Configuring the wait time between two downloads to prevent the web server from becoming overloaded
Added:   Improved display of the download process
Added:   Optimizing the Display of Metadata
Fixed:   Cover display optimized
Fixed:   The folder name now includes the story's ID so that stories with the same name can be distinguished from one another
Changed: refac of the sourcecode

## [1.1.0] - 2026-07-05

Added:   File names begin with a four-digit number
Added:   The page title has been updated to include the chapter heading
Added:   Properties such as description, author, creation date and category have been added
Added:   The folder name includes the modification date
Added:   The configuration can be set to show or hide errors when loading images
Fixed:   Incorrect HTML links, such as 'Add a link chapter', no longer cause the programme to crash
Fixed:   Crash when loading invalid JavaScript
Fixed:   The new 'Write a chapter' button was being ignored
Fixed:   If an image could not be loaded, no empty image file was saved
Fixed:   Crash if the URL does not exist
Changed: Refactoring of the source code

## [1.0.0] - 2025-12-30

First release, see README.md
