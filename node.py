# (c) 2025-2026 by IsibisiCoder, MIT-License, https://github.com/IsibisiCoder
class Node:
    def __init__(self, value):
        self.value = value
        self.parent = None
        self.children = []

    def add_child(self, child_node):
        if child_node.parent is not None:
            child_node.parent.children.remove(child_node)

        child_node.parent = self
        if child_node not in self.children:
            self.children.append(child_node)

    @staticmethod
    def contains(debug, queue, url) -> Node | None:
        for node in queue:
            if node.value.url == url:
                if debug:
                    print(f'Search for {url}')
                    print(f'found Node: {node.value.id} / {node.value.url}')
                return node
            if debug:
                print(f'Child: false => {url}')
        return None

    @staticmethod
    def check_all_chapters(debug, queue):
        for node in queue:
            for link in node.value.links:
                contains_node = node.new_contains(debug, queue, link.url)
                if contains_node is not None and contains_node.value is not None:
                    link.set_chapter(contains_node.value)

                    if not link.redirect:
                        continue
                    if debug:
                        print(f'  Redirect, searching for {link.url} (Chapter: {node.value.counter}-{node.value.chapter_id})')
                        print(f'  change link.url: {link.url} => {contains_node.value.url}')
                    link.url = contains_node.value.url
        return
