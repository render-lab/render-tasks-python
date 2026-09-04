"""Minimal regex HTML extraction, matching the TS reference (not a DOM parser)."""

import re
from urllib.parse import urljoin, urlsplit

from . import types as t

ENTITIES = {
    "&amp;": "&",
    "&lt;": "<",
    "&gt;": ">",
    "&quot;": '"',
    "&#39;": "'",
    "&apos;": "'",
    "&nbsp;": " ",
}


def decode(value: str) -> str:
    value = re.sub(r"&amp;|&lt;|&gt;|&quot;|&#39;|&apos;|&nbsp;", lambda m: ENTITIES[m[0]], value)
    value = re.sub(r"&#(\d+);", lambda m: chr(int(m[1])), value)
    return re.sub(r"&#x([0-9a-f]+);", lambda m: chr(int(m[1], 16)), value, flags=re.I)


def resolve(href: str, base: str | None) -> str:
    if not base:
        return href
    try:
        return urljoin(base, href)
    except ValueError:
        return href


def host(url: str) -> str | None:
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        if hostname is None:
            return None
        hostname = hostname.encode("idna").decode().lower()
        if ":" in hostname:
            hostname = "[" + hostname + "]"
        port = parsed.port
        if port is not None and port != {"http": 80, "https": 443, "ftp": 21}.get(parsed.scheme):
            hostname += ":" + str(port)
        return hostname
    except ValueError:
        return None


def title(html: str) -> str:
    found = re.search(r"<title[^>]*>([\s\S]*?)</title>", html, re.I)
    return decode(found[1]).strip() if found else ""


def links(html: str, base: str | None = None) -> list[str]:
    result: dict[str, None] = {}
    for href in re.findall(r"<a\b[^>]*\bhref\s*=\s*[\"']([^\"']+)[\"']", html, re.I):
        href = href.strip()
        if href and not re.match(r"javascript:|mailto:|tel:|#", href, re.I):
            result[resolve(href, base)] = None
    return list(result)


def strip_elements(html: str) -> str:
    for tag in ("script", "style", "noscript", "title"):
        html = re.sub(r"<" + tag + r"\b[\s\S]*?</" + tag + ">", " ", html, flags=re.I)
    return html


def visible_text(html: str) -> str:
    value = strip_elements(html)
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"</(p|div|section|article|h[1-6]|li|tr|blockquote)>", "\n", value, flags=re.I)
    value = decode(re.sub(r"<[^>]+>", " ", value))
    value = re.sub(r"[^\S\n]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return "\n".join(line.strip() for line in value.split("\n")).strip()


def strip_tags(value: str) -> str:
    return re.sub(r"\s+", " ", decode(re.sub(r"<[^>]+>", " ", value))).strip()


def markdown(html: str, base: str | None = None) -> str:
    value = strip_elements(html)
    for level in range(1, 7):
        hashes = "#" * level

        def heading(m: re.Match[str], hashes: str = hashes) -> str:
            return "\n\n" + hashes + " " + strip_tags(m[1]) + "\n\n"

        value = re.sub(
            rf"<h{level}\b[^>]*>([\s\S]*?)</h{level}>",
            heading,
            value,
            flags=re.I,
        )
    value = re.sub(
        r"<li\b[^>]*>([\s\S]*?)</li>", lambda m: "\n- " + strip_tags(m[1]), value, flags=re.I
    )
    for tags, marker in [("strong|b", "**"), ("em|i", "*")]:

        def emphasis(m: re.Match[str], marker: str = marker) -> str:
            text = strip_tags(m[2])
            return marker + text + marker if text else ""

        value = re.sub(r"<(" + tags + r")\b[^>]*>([\s\S]*?)</\1>", emphasis, value, flags=re.I)

    def anchor(m: re.Match[str]) -> str:
        text = strip_tags(m[2])
        return f"[{text}]({resolve(m[1].strip(), base)})" if text else ""

    value = re.sub(
        r"<a\b[^>]*\bhref\s*=\s*[\"']([^\"']+)[\"'][^>]*>([\s\S]*?)</a>", anchor, value, flags=re.I
    )
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"</(p|div|section|article|blockquote|tr|ul|ol)>", "\n\n", value, flags=re.I)
    value = decode(re.sub(r"<[^>]+>", " ", value))
    value = re.sub(r"[^\S\n]+", " ", value)
    value = "\n".join(line.strip() for line in value.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def attrs(tag: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(r"([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(\"([^\"]*)\"|'([^']*)')", tag):
        result[match[1].lower()] = match[3] if match[3] is not None else match[4]
    return result


def metadata(html: str) -> t.PageMetadata:
    def meta(attr: str, value: str) -> str:
        for tag in re.findall(r"<meta\b[^>]*>", html, re.I):
            pairs = attrs(tag)
            if pairs.get(attr, "").lower() == value and "content" in pairs:
                return decode(pairs["content"]).strip()
        return ""

    result: t.PageMetadata = {"title": title(html), "description": meta("name", "description")}
    og_title, og_image = meta("property", "og:title"), meta("property", "og:image")
    if og_title:
        result["ogTitle"] = og_title
    if og_image:
        result["ogImage"] = og_image
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        pairs = attrs(tag)
        if pairs.get("rel", "").lower() == "canonical" and pairs.get("href"):
            canonical = decode(pairs["href"]).strip()
            if canonical:
                result["canonical"] = canonical
            break
    return result
