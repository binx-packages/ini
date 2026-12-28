"""
What Git makes of small configuration files, for tests/programs_test.bx:

    python3 -I tools/compare/git.py > tests/data/git.txt

A line for each, as JSON: the text, and a list of names and values. A key without a
value has null, and null instead of the list is a file that Git refuses.
"""
import json
import random
import subprocess

random.seed(7)

VALUES = [
    "", "word", "two  words", "true", "5", "8k", '"quoted"', '"a b "', 'a" b "c', '"a;b"', "a ; c", "a;c", "a#c", '"a#b" # c', '"a\\"b"', "a\\tb", "a\\nb", "a\\\\b", "\\q", "C:\\dir",
    '"open', "one\\\ntwo", "one \\\n   two", '"one\\\ntwo"', "\\", "  spaces  ", "é", "a=b", "'a b'", '""', '"" x', "a\\bc", '\\"', "a\\", "!f() { :; }; f", "+refs/heads/*:refs/remotes/origin/*",
]
KEYS = ["name", "Name", "two-words", "k1", "1k", "a_b", "a.b", "é", "-a", " name", "\tname", "name "]
SECTIONS = [
    "[one]", "[One]", '[one "Two"]', '[one "two"]', '[One "a.b"]', '[one "a\\"b"]', '[one "a\\\\b"]', '[one "a\\b"]', "[one.Two]", "[one]name=1", "[one] name = 1", "[one] ; c", "[ one ]", "[]", "[one", '[one "two]',
    '[one"two"]', '[one "two" ]', "[a-b]", "[a_b]", '[one ""]', "  [one]", '[one "é"]',
]
OTHERS = ["", "; c", "# c", "  # c", "name", "  name  ", "name # c", "= 1", "name x"]


def show(text):
    done = subprocess.run(["git", "config", "--file", "-", "-z", "--list"], input=text.encode(), capture_output=True, cwd="/")
    out = None
    if done.returncode == 0:
        out = []
        for entry in done.stdout.decode().split("\0")[:-1]:
            name, _, value = entry.partition("\n")
            out.append([name, value if "\n" in entry else None])
    print(json.dumps([text, out], ensure_ascii=False))


for value in VALUES:
    show(f"[one]\nname = {value}\n")
    show(f"[one]\nname={value}")
    show(f"[one]\r\n\tname = {value}\r\n\tlast = 1\r\n")
for section in SECTIONS:
    show(f"{section}\nname = 1\n{section}\nother = 2\n")
for key in KEYS:
    show(f"[one]\n{key} = 1\n{key}\n")
for _ in range(1200):
    text = ""
    for _ in range(random.randint(1, 5)):
        r = random.random()
        if r < 0.2 or text == "":
            text += random.choice(SECTIONS[:12])
        elif r < 0.3:
            text += random.choice(OTHERS[:7])
        else:
            text += random.choice(KEYS[:3] + KEYS[-3:]) + random.choice([" = ", "=", " =", "= "]) + random.choice(VALUES)
        text += "\n"
    show(text)
