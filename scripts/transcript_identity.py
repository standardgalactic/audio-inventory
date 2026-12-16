import hashlib
import re
import unicodedata


def clean_text(text):
    # Remove website metadata without altering dialogue.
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

    text = unicodedata.normalize("NFC", text)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = "\n".join(
        line.rstrip() for line in text.splitlines()
    )

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def lexical_hash(text):
    normalized = unicodedata.normalize(
        "NFKC", text
    ).casefold()

    words = re.findall(r"\b\w+\b", normalized)

    return hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()
