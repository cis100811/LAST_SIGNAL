"""Named scenes callable from events via {"op": "scene", "name": ...}."""
from __future__ import annotations


def make(name, app, world, args):
    if name == "save":
        from .saveload import SaveLoadScene
        return SaveLoadScene(app, "save", world)
    if name == "document":
        from .document import DocumentScene
        return DocumentScene(app, args["id"])
    if name == "chapter":
        from .chapter import ChapterCard
        return ChapterCard(app, args)
    raise KeyError(name)
