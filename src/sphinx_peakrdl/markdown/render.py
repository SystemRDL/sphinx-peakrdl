from typing import TYPE_CHECKING, List
import copy
import functools
import os

from docutils import nodes
from docutils.utils import new_document

from .md_parsers import MD_DOCUTILS, MD_HTML

if TYPE_CHECKING:
    from docutils.frontend import Values


@functools.lru_cache(maxsize=None)
def _default_settings() -> "Values":
    # new_document() rebuilds docutils' default settings on every call when none
    # are given, which is about a third of the cost of rendering a description
    return new_document("").settings


# Register maps repeat the same descriptions many times. Bounded because each
# entry keeps its render document alive
@functools.lru_cache(maxsize=4096)
def _render(md_string: str, src_path: str) -> List[nodes.Node]:
    # The MyST renderer writes to document.settings, so give it a private copy
    MD_DOCUTILS.options["document"] = new_document(src_path, copy.copy(_default_settings()))

    env = {
        "relative-images": os.path.dirname(src_path)
    }

    doc = MD_DOCUTILS.render(md_string, env)
    assert isinstance(doc, nodes.document)

    # MyST renderer will produce a top-level document.
    # Return the children so that they can be grafted into an existing document
    return doc.children


def render_to_docutils(md_string: str, src_path: str, src_line_offset: int = 0) -> List[nodes.Element]:
    # Callers graft and mutate the returned nodes, so hand out copies
    return [_clone(node, src_line_offset) for node in _render(md_string, src_path)]


def _clone(node: nodes.Node, line_offset: int) -> nodes.Node:
    # Not Node.deepcopy(): it fills in line numbers the renderer left unset
    new = node.copy()
    if new.line is not None:
        new.line += line_offset
    for child in node.children:
        new_child = _clone(child, line_offset)
        new_child.parent = new
        new.children.append(new_child)
    return new


def render_to_html(md_string: str) -> str:
    doc = MD_HTML.render(md_string)
    return doc
