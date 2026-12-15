import unicodedata
from pathlib import PurePosixPath

def publication_key(repository, path):
    p = PurePosixPath(path)

    stem = unicodedata.normalize(
        "NFKC", p.stem
    ).casefold()

    return (
        repository,
        str(p.parent),
        stem,
    )
