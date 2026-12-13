# Project Overview & Goals
- **Purpose:** A CLI tool written in Python that retrieves the HTML content of a specified URL from the chyoa.com website and saves it locally as a file. The page contains additional links to other sections. These web pages are also retrieved and saved as files.
- **Target Audience:** Users who would like to read and archive the stories from the chypoa website offline.
- **Focus:** Reliable login using sessions, reliability, clean error handling (timeouts, HTTP errors), and safe handling of filenames. Recursion should be avoided by using a queue.

# Features
- Links can point to new pages, but they can also use a redirect to point to existing pages. If there is a redirect, the links must not be followed any further, as this would otherwise result in a circular reference. Since this page may not have been loaded yet, the URL must be correctly updated at the end of each page load.

# Tech Stack & Libraries
- **Language:** Python 3.17+
- **HTTP Client:** `requests` (for synchronous requests)
- **HTML Parsing:** `beautifulsoup4` (for cleaning or extracting plain text)
- **CLI:** Standard library `argparse`
- **Tests:** `pytest`

# Language
- The programming language is English. This applies to variables, methods, comments, and the README.

# Target Website chyoa.com
- The website uses PHP 8.5, Laravel 13, and Linux as its tech stack

Sample of a website of a webpage from chyoa.com (Example: https://chyoa.com/story/1234)
```
└── Chapter 1
    ├─ Chapter 2.1
    │  └─ Chapter 3.1
    │     └─ Chapter 4.1
    │        └─ Chapter 5.1
    │        └─ Chapter 6.1 (Link => Redirect to Chapter 3.1, two lines after chapter 2.2)
    ├─ Chapter 2.2
    │  └─ Chapter 3.1
    └─ Chapter 2.3
       └─ Chapter 3.1
         └─ Chapter 4.1
              ├─ Chapter 5.1
              └─ Chapter 5.2
```

filename of the html-sites:  

```
└── 0001-Chapter_1_'Title'.html
    ├─ 0002-Chapter_2_'Title'.html
    │  └─ 0005-Chapter_3_'Title'.html
    │     └─ 0008-Chapter_4_'Title'.html
    │        └─ 0010-Chapter_5_'Title'.html
    │        └─ => redirect, no file to store
    ├─ 0003-Chapter_2_'Title'.html
    │  └─ 0006-Chapter_3_'Title'.html
    └─ 0004-Chapter_2_'Title'.html
       └─ 0007-Chapter_3_'Title'.html
          └─ 0009-Chapter_4_'Title'.html
              ├─ 0011-Chapter_5_'Title'.html
              └─ 0012-Chapter_5_'Title'.html
```

```
└── 0001-0001-Chapter_1_'Title'.html
    ├─ 0002-0001-Chapter_2_'Title'.html
    │  └─ 0003-0001-Chapter_3_'Title'.html
    │     └─ 0004-0001-Chapter_4_'Title'.html
    │        └─ 0005-0001-Chapter_5_'Title'.html
    │        └─ => redirect, no file to store
    ├─ 0002-0002-Chapter_2_'Title'.html
    │  └─ 0003-0001-Chapter_3_'Title'.html
    └─ 0002-0003-Chapter_2_'Title'.html
       └─ 0003-0001-Chapter_3_'Title'.html
         └─ 0004-0001-Chapter_4_'Title'.html
              ├─ 0005-0001-Chapter_5_'Title'.html
              └─ 0005-0002-Chapter_5_'Title'.html
```
