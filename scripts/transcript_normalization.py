import re
import html
import hashlib
import unicodedata

def extract_text(text, extension):
    if extension in {".vtt", ".srt"}:
        passages = []

        for block in re.split(r"\n\s*\n", text):
            lines = block.splitlines()

            for i, line in enumerate(lines):
                if "-->" in line:
                    passages.extend(lines[i + 1:])
                    break

        text = "\n".join(passages)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)

    else:
        text = re.sub(
            r"\A---[ \t]*\n.*?\n---[ \t]*\n",
            "",
            text,
            count=1,
            flags=re.S,
        )

        text = re.sub(
            r"{%\s*(?:raw|endraw)\s*%}",
            "",
            text,
        )

    return text

def tokenize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.findall(r"\b\w+\b", text.casefold())

def lexical_hash(words):
    return hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

def read_words(path, extension):
    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )
    return tokenize(extract_text(text, extension.lower()))
