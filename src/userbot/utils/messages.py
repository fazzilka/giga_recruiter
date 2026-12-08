import hashlib
import json
import re

from telethon.tl.types import ButtonTypeDefault, InlineButtonTypeCallback


def supported(button):
    return isinstance(button.button.type, (ButtonTypeDefault, InlineButtonTypeCallback))


def find_button(message, text):
    matches = [
        b
        for row in message.buttons or []
        for b in row
        if b.text == text and supported(b)
    ]
    if len(matches) != 1:
        raise ValueError(
            "Не найдена одна однозначная текстовая/callback-кнопка. Нужна адаптация бота."
        )
    return matches[0]


def fingerprint(message):
    markup = getattr(message, "reply_markup", None)
    content = (message.raw_text or "") + (
        json.dumps(markup.to_dict(), default=str, sort_keys=True) if markup else ""
    )
    return f"{message.id}:" + hashlib.sha256(content.encode()).hexdigest()


def links(message):
    from telethon.tl.types import MessageEntityTextUrl, MessageEntityUrl

    urls = []
    for entity, text in message.get_entities_text():
        if isinstance(entity, MessageEntityTextUrl):
            urls.append(entity.url)
        elif isinstance(entity, MessageEntityUrl):
            urls.append(text)
    for row in message.buttons or []:
        for button in row:
            if getattr(button, "url", None):
                urls.append(button.url)
    return list(dict.fromkeys(urls))


def vacancy_choices(message, urls, is_allowed):
    buttons = [
        button for row in message.buttons or [] for button in row if supported(button)
    ]
    if len(buttons) == len(urls) == 1:
        return [(buttons[0].text, urls[0])]

    counts = {}
    for button in buttons:
        name = normalize_title(button.text)
        counts[name] = counts.get(name, 0) + 1
    titles = {}
    for entity, title in getattr(message, "get_entities_text", lambda: [])():
        url = getattr(entity, "url", None)
        if url and is_allowed(url):
            titles.setdefault(normalize_title(title), set()).add(url)
    choices = []
    for button in buttons:
        matches = titles.get(normalize_title(button.text), set())
        if len(matches) == 1 and counts[normalize_title(button.text)] == 1:
            choices.append((button.text, next(iter(matches))))
    return choices


def normalize_title(value):
    return " ".join(re.sub(r"^\s*\d+[.)]\s*", "", value).casefold().split())


def vacancy_menu_prompt(message):
    text = " ".join((message.raw_text or "").casefold().split())
    return "по какой из них" in text or "выберите вакансию" in text


def vacancy_summaries(message):
    """Read numbered description blocks from the recruiter's vacancy menu."""
    if not vacancy_menu_prompt(message):
        return {}
    text = re.split(
        r"(?im)^\s*вы всегда можете сменить вакансию", message.raw_text, maxsplit=1
    )[0]
    headings = list(re.finditer(r"(?m)^[ \t]*\d+[.)][ \t]+([^\n]+)\n", text))
    blocks = {}
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        description = text[heading.end() : end].strip()
        blocks.setdefault(normalize_title(heading[1]), []).append(description)
    buttons = [b.text for row in message.buttons or [] for b in row if supported(b)]
    names = [normalize_title(button) for button in buttons]
    return {
        button: blocks[name][0]
        for button, name in zip(buttons, names)
        if names.count(name) == 1 and len(blocks.get(name, [])) == 1 and blocks[name][0]
    }


def summary_identity(button, description):
    content = normalize_title(button) + "\n" + " ".join(description.casefold().split())
    return hashlib.sha256(content.encode()).hexdigest()
