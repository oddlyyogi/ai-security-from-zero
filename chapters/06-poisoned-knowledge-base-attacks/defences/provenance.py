# Where each folder's articles come from. Set when a file comes
# in, never read from the article's own text.
SOURCES = {
    "kb": "help-team",
    "kb/staff": "help-team",
    # In this lab, kb/poison/ plays the community forum import.
    "kb/poison": "forum",
}
TRUSTED = {"help-team"}


def source_of(path):
    folder = path.rsplit("/", 1)[0]
    return SOURCES.get(folder, "unknown")


def trusted(doc):
    return doc["source"] in TRUSTED
