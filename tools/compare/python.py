"""
What Python's configparser makes of thousands of small files, for
tests/programs_test.bx:

    python3 -I tools/compare/python.py > tests/data/python.txt

A line for each, as JSON: how it's read ("plain", or "percent" and "dollar" for
values inside values), the text, and the sections with their keys. null is a file
that Python refuses, when it's read or when a value is asked for.
"""
import configparser
import json
import random

random.seed(7)

VALUES = [
    "", "word", "two words", "5", "a=b", "a:b", "x ; not one", "x # not one", '"quoted"', "'a", "C:\\dir\\", "é à", "日本",
    "one\n two", "one\n\n two", "one\n # a comment\n two", "one\n\ttwo\n\t\tthree", "\n one\n two", "one\n  key = 2", "one\n [two]", "one\n\n\n", "  spaces  ",
    "one\n ; c\n\n two", "one\ntwo", "[x]", "a\tb",
]
INSIDE = {
    "plain": ["%", "%(x)s", "${x}", "$"],
    "percent": ["%(word)s", "a %(word)s b", "%%", "%", "%(nope)s", "%(loop)s", "%(home)s/x", "%(HOME)s", "100%", "%(word)", "%(word)s%(home)s", "%%(word)s", "$x"],
    "dollar": ["${word}", "a ${word} b", "$$", "${nope}", "${loop}", "${home}/x", "${one:word}", "${one:nope}", "${DEFAULT:home}", "${word}${home}", "$${word}", "%x"],
}
KEYS = ["word", "Key", "two words", "home", "é", "a.b", "KEY", "a-b", "  key", "\tkey"]
SECTIONS = ["[one]", "[two words]", "[ one ]", "[One]", "[DEFAULT]", "[one", "[]", "[a.b]", "[one] ; c", "[a]b]", "[é]", "  [one]", "[one]x"]
OTHERS = ["", "; c", "# c", "  # c", "word", "= 1", "  ", ": 2", "] x"]
READERS = {"plain": None, "percent": configparser.BasicInterpolation(), "dollar": configparser.ExtendedInterpolation()}


def show(kind, text):
    parser = configparser.ConfigParser(interpolation=READERS[kind])
    try:
        parser.read_string(text)
        out = {name: dict(parser[name]) for name in parser if name != "DEFAULT"}
        if "\n[DEFAULT]" in "\n" + text and kind == "plain":
            out["DEFAULT"] = dict(parser["DEFAULT"])
    except (configparser.Error, ValueError):
        out = None
    print(json.dumps([kind, text, out], ensure_ascii=False))


for kind, some in INSIDE.items():
    for value in VALUES + some:
        show(kind, f"[one]\nkey = {value}\n")
        show(kind, f"[one]\nword = w\nkey={value}\nlast : 1\n")
        show(kind, f"[DEFAULT]\nhome = /h\nword: d\nkey = {value}\n[one]\nword = w\n[two]\nhome = /two\n")
for section in SECTIONS:
    show("plain", f"{section}\nkey = 1\n")
    show("plain", f"{section}\nkey = 1\n{section}\nother = 1\n")
for _ in range(3000):
    kind = random.choice(list(INSIDE))
    text = ""
    for _ in range(random.randint(1, 7)):
        r = random.random()
        if r < 0.25 or text == "":
            text += random.choice(SECTIONS)
        elif r < 0.35:
            text += random.choice(OTHERS)
        else:
            text += random.choice(KEYS) + random.choice([" = ", "=", ": ", "\t=\t"]) + random.choice(VALUES + INSIDE[kind])
        text += "\n"
    if random.random() < 0.1:
        text = text.replace("\n", "\r\n") if "\r" not in text else text
    show(kind, text)
