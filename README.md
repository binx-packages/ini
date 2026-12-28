# ini

Simple settings files for [BinX](https://binx-lang.org): `.ini`, `.cfg`, `.conf`, `.gitconfig`, Java's `.properties`, and the ones that PHP and Python read. It fills your own types, or gives values by name, and it changes a file without touching its comments. In PHP the first part is `parse_ini_string`.

```binx
import ini

type Server {
  host: String = "127.0.0.1"
  port: Int
  cafes: List[String] = []
}

type Settings {
  city: String
  server: Server
}

fn main() -> ! {
  let text = "city = Montreal\n\n[server]\nport = 8080   ; behind the proxy\ncafes = Plateau, Laval\n"

  let s: Settings = ini.read(text)
  print(s.server.port)                           // 8080
  print(s.server.cafes.len())                    // 2

  let new = ini.open(text).section("server").set("port", 9000)
  print(new.section("server").key("port").source())    // port = 9000   ; behind the proxy
}
```

- **Seven dialects.** No two programs read these files in the same way. `ini.options(ini.Php)` reads as PHP does, `ini.Git` as Git, and each rule can be changed.
- **Changes touch one thing.** Comments, empty lines, quotes and order stay as they were, byte for byte.
- **Messages with a line and a column**, and all the wrong values of a file at once.
- **Safe with hostile files.** There are limits on size, on depth, and on values that stand for others, which are off until you ask for them.
- **Checked against the real programs**: PHP, Python, Git and Java, on more than 13,000 files.

It needs no permission: your program reads the file, and this package only sees its text.

## Installing

```sh
binx add github.com/binx-packages/ini
```

It brings one other package, `jsonvalue`, which holds trees of values.

## Contents

- [Reading into your own type](#reading-into-your-own-type)
- [Reading by name](#reading-by-name)
- [Reading into a tree](#reading-into-a-tree)
- [Dialects](#dialects)
- [Settings for reading](#settings-for-reading)
- [Values inside values](#values-inside-values)
- [Changing a file](#changing-a-file)
- [Writing](#writing)
- [When something is wrong](#when-something-is-wrong)
- [Files that aren't UTF-8](#files-that-arent-utf-8)
- [Hostile files](#hostile-files)
- [Compared with Go, Rust and PHP](#compared-with-go-rust-and-php)
- [Speed](#speed)
- [Limits](#limits)
- [Tests](#tests)

## Reading into your own type

What stands before the first section fills the type's own fields, and each section fills a field that has fields. A field with a default, or a `T?`, may be missing from the file.

```binx
type Log {
  path: String
  debug: Bool = false
}

type App {
  name: String
  ratio: Float?
  log: Log
}

let app: App = ini.read("name = shop\n[log]\npath = /var/log/shop.log\ndebug = on\n")
print(app.log.debug)                             // true
```

| Function | Gives |
|---|---|
| `ini.read(text)` | Your type |
| `ini.read_with(text, options)` | The same, with [a dialect](#dialects) or [settings](#settings-for-reading) |
| `ini.read_over(base, text)`, `ini.read_over_with(base, text, options)` | `base`, with what the text says in place of its values |
| `ini.decode(text)`, `ini.decode_with(text, options)` | The same as `read` and `read_with`, by the names that `json` and `toml` use |

The file has only texts, and the type says what they mean:

| Field | In the file |
|---|---|
| `Int`, `Float`, `Decimal` | `8080`, `-5`, `2.5`, `1e3`, `0x1F`. For Git also `8k`, `2m`, `1g` |
| `Bool` | `true`, `yes`, `on`, `1`, and `false`, `no`, `off`, `0`, in large or small letters |
| `time.Time` | `2026-12-28T09:30:00-05:00` |
| `List[T]` | `a, b, c` on one line, or the key on several lines with `twice: ini.AllCount`. `items` says what stands between them |
| An enum with texts | One of them |
| A type of yours, `Map[String, T]` | A section. `[server.tls]` is the field `tls` of `server` |
| `T?` | `none` when the key isn't there, or when it's empty and the type is a number, a `Bool` or a date |

**Keys with a `-`** fill a field with a `_` when you ask: `ini.Options(dashes: true)` puts `max-size` into `max_size`. `rename` gives a key any other name: `ini.Options(rename: {"type": "kind"})`.

**Defaults that your program works out** go in `base`:

```binx
type Server {
  host: String
  port: Int
}

let s = ini.read_over(Server("db.example.ca", 5432), "port = 5433")
print(s.host, " ", s.port)                       // db.example.ca 5433
```

## Reading by name

`ini.open` keeps the file open. It gives values by name, and [changes](#changing-a-file) them.

```binx
let doc = ini.open("city = Laval\n[server]\nport = 8080\ntimeout = 1m30s\n")
let server = doc.section("server")

print(doc.get("city") ?? "Montreal")             // Laval
print(server.key("port").int() ?? 80)            // 8080
print(server.key("timeout").ms() ?? 0)           // 90000
print(server.get("host") ?? "nobody")            // nobody
for key in server.keys() {
  print(key)                                     // port, then timeout
}
```

| A file | |
|---|---|
| `ini.open(text)`, `ini.open_with(text, options)` | Opens it. An empty text starts a new file |
| `doc.get(key)`, `doc.all(key)`, `doc.has(key)`, `doc.key(key)`, `doc.keys()` | For the keys before the first section: all there are in `.properties` |
| `doc.section(name)`, `doc.sections()` | One, which may not exist, and all of them |
| `doc.sections_called(name)` | Each of several `[peer]`, with its own keys |
| `doc.decode()`, `doc.value()` | Your own type, and a [tree](#reading-into-a-tree) |
| `doc.text()` | The file |

| A section | |
|---|---|
| `s.name`, `s.exists()`, `s.line()` | |
| `s.get(key)`, `s.has(key)`, `s.keys()` | |
| `s.all(key)` | Every value of a key that comes more than once |
| `s.key(key)` | The key itself, see below |
| `s.lines()` | The text between this section and the next one |
| `s.decode()` | A type with only this section |
| `s.comment()`, `s.comment_above()` | The one on its line, and those above it |

| A key | |
|---|---|
| `k.name`, `k.exists()` | |
| `k.text()`, `k.int()`, `k.float()`, `k.decimal()`, `k.bool()`, `k.time()` | `none` when it isn't there, or when it's something else |
| `k.ms()` | `90s`, `1h30m`, `250ms`, `2d`, in milliseconds |
| `k.list(by)` | Its text cut in pieces: `k.list(",")` |
| `k.line()`, `k.column()`, `k.source()` | Where its value is, and its piece of the file |
| `k.comment()`, `k.comment_above()` | |

## Reading into a tree

For a file whose shape you don't know:

```binx
let text = "a = 1\n[b]\nc = 2\n[b.d]\ne = 3\n"
print(ini.to_json(text))                         // {"a":"1","b":{"c":"2","d":{"e":"3"}}}
```

`ini.parse(text)` gives the same as a `jsonvalue.Value`, and `ini.valid(text, options)` only says whether it can be read. Each has a form with settings: `to_json_with`, `parse_with`. The values are texts, except with `ini.PhpTyped`.

## Dialects

```binx
let text = "debug = on\nport = 5\nhosts[] = a\nhosts[] = b\n"

print(ini.to_json_with(text, ini.options(ini.Php)))        // {"debug":"1","port":"5","hosts":["a","b"]}
print(ini.to_json_with(text, ini.options(ini.PhpTyped)))   // {"debug":true,"port":5,"hosts":["a","b"]}
```

| | Text | For |
|---|---|---|
| `ini.Usual` | `"ini"` | What most programs agree on. You get this one when you say nothing |
| `ini.Php` | `"php"` | `parse_ini_string($text, true)`: `on` is `"1"`, `a[] = x` a list, `E_ALL & ~E_NOTICE` a calculation |
| `ini.PhpRaw` | `"php-raw"` | The same with `INI_SCANNER_RAW` |
| `ini.PhpTyped` | `"php-typed"` | The same with `INI_SCANNER_TYPED` |
| `ini.Python` | `"python"` | `configparser`: values go on over indented lines, `[DEFAULT]` has the keys that all sections share, a key can't come twice |
| `ini.Git` | `"git"` | `.gitconfig`: `[remote "origin"]` is the section `remote.origin`, a key alone is true |
| `ini.Properties` | `"properties"` | Java's: no sections, `\u00e9`, and `key value` without a sign between them |

`ini.options("php")` works too, for a dialect that comes from a setting.

**PHP** has constants: give the ones that a file uses in `constants`. `${name}` is looked for in `names`, because PHP takes it from the server's settings and environment:

```binx
var o = ini.options(ini.Php)
o.constants = {"E_ALL": "30719", "E_NOTICE": "8"}
o.names = {"HOME": "/home/cafe"}
o.inside = ini.Dollar
print(ini.to_json_with("level = E_ALL & ~E_NOTICE\nlogs = $\{HOME}/logs", o))   // {"level":"30711","logs":"/home/cafe/logs"}
```

**`.properties`** have names with dots. In a tree they stay whole, as in Java. In your own type `server.port` fills the field `port` of `server`:

```binx
type Server {
  port: Int
}

type App {
  server: Server
  city: String
}

let app: App = ini.read_with("server.port=8080\ncity=Montr\\u00e9al\n", ini.options(ini.Properties))
print(app.server.port, " ", app.city)            // 8080 Montréal
```

## Settings for reading

Start from a dialect and change what is different:

```binx
var o = ini.options(ini.Usual)
o.twice = ini.AllCount
o.comments = "#"
print(ini.to_json_with("# hosts\nhost = a\nhost = b\n", o))    // {"host":["a","b"]}
```

What `ini.Usual` has:

| How a line is read (`Usual` and `Python`) | | |
|---|---|---|
| `comments`, `comments_after` | `";#"`, `";#"` | The signs of a comment at the start of a line, and after a value |
| `comment_after_space` | `true` | After a value only behind a space: `a#b` is a value |
| `separators` | `"=:"` | What stands between a key and its value |
| `quotes` | `true` | Takes off the `""` or `''` around a value |
| `long_quotes` | `true` | Values of several lines, between two `"""` or between two `` ` `` |
| `escapes` | `ini.OfQuotes` | Where a `\` means something. `Nowhere`; `OfQuotes`: only `\"` and `\\` between quotes, so `"C:\new"` is what it looks like; `InQuotes`: `\n`, `\t`, `\u00e9` too; `Everywhere`: also without quotes |
| `continued` | `ini.Never` | How a value goes on over the next line: `Never`, `AfterBackslash`, `WhenIndented` |
| `bare_keys` | `false` | A key alone on its line, like `skip-networking`, is `"true"` |
| `skip_wrong_lines` | `false` | Leaves out what can't be read |
| `numbered_keys` | `false` | The keys called `-` become `#1`, `#2`, `#3` |
| `text_sections` | `[]` | Sections with any text in them, for `section.lines()` |

| Names (every dialect) | | |
|---|---|---|
| `twice`, `sections_twice` | `ini.LastCounts`, `ini.AllCount` | A key, or a section, that comes twice: `LastCounts`, `FirstCounts`, `AllCount` (a list; the keys of both), `Refused` |
| `any_case_keys`, `any_case_sections` | `false` | `Port` and `port` are the same |
| `needs_section` | `false` | Refuses keys before the first section |
| `child` | `"."` | `[server.tls]` is inside `[server]`. `""` when nothing is |
| `inherits` | `false` | A key that `[server.tls]` doesn't have is looked for in `[server]` |
| `shared_section` | `""` | The section whose keys all the others have too |

| Values | | |
|---|---|---|
| `inside`, `names` | `ini.Nothing`, `{}` | See [Values inside values](#values-inside-values) |
| `constants` | `{}` | For PHP, what words without quotes stand for |

| Filling a type | | |
|---|---|---|
| `known_keys` | `false` | Refuses keys that the type doesn't have, and says which one was meant |
| `dashes`, `rename` | `false`, `{}` | `max-size` for the field `max_size`, and any other names |
| `items` | `","` | What stands between the items of a list |
| `max_faults` | `100` | How many wrong values to name |

`max_size`, `max_depth` and `max_inside` are in [Hostile files](#hostile-files).

## Values inside values

Some files have values that stand for others: `log = ${base}/log`. This is off, and `${base}` is only text, until you say which form the file has:

```binx
var o = ini.options(ini.Usual)
o.inside = ini.Dollar
o.names = {"HOME": "/home/cafe"}
let doc = ini.open_with("base = $\{HOME}/app\n[log]\nfile = $\{base}/$\{server:name}.log\n[server]\nname = web\n", o)
print(doc.section("log").get("file") ?? "")      // /home/cafe/app/web.log
```

| `inside` | |
|---|---|
| `ini.Nothing` | |
| `ini.Percent` | `%(name)s`, as Python writes it. `%%` is one `%` |
| `ini.Dollar` | `${name}`, and `${section:name}` for another section. `${:name}` is a key before the first section. `$$` is one `$` |

A name is looked for in the section itself, then in those around it and in the shared one, then before the first section, and last in `names`. The package never looks at the environment: put there what the file may use.

All of them are worked out when the file is opened. One that stands for itself is a failure with the way it goes (`b -> c -> d -> b`), and so is a name that nothing has. Together they may give 16 MB of text, so a small file can't fill the memory.

## Changing a file

Each change gives a new document, and all the rest of the file stays as it was. Changes can follow one another:

```binx
let text = "; the shop\nname = Cafe\n\n[server]\n# keep in step with the proxy\nport   = 8080  ; public\nhost   = db.example.ca\n"
let doc = ini.open(text)
let new = doc
  .section("server").set("port", 9000)
  .section("server").set("ssl", true)
  .section("log").set("path", "/var/log/cafe.log")
  .set_comment("name", "as on the door")
print(new.text() == "; the shop\nname = Cafe  ; as on the door\n\n[server]\n# keep in step with the proxy\nport   = 9000  ; public\nhost   = db.example.ca\nssl    = true\n\n[log]\npath = /var/log/cafe.log\n")   // true
```

A new key is written like the ones beside it: their spaces, their sign, their indent. A section that isn't there is added at the end.

| Of a section, and of the file for the keys before the first one | |
|---|---|
| `set(key, value)` | A text, a number, true or false, or a list. Adds the key when it isn't there |
| `add(key, value)` | One more line with the same key |
| `remove(key)` | With the comments above it. Nothing happens when it isn't there |
| `rename(key, name)` | |
| `set_comment(key, text)`, `set_comment_above(key, text)` | `""` takes it away |

| Of a section only | |
|---|---|
| `set_value(key, v)`, `add_value(key, v)` | With a `jsonvalue.Value` |
| `set_own_comment(text)` | Above the section |
| `rename_to(name)` | With the sections inside it |
| `remove_all()` | The section, its keys, and those inside it |

| Of the file only | |
|---|---|
| `add_section(name)` | An empty one |
| `merge(value)`, `merge_value(v)` | Puts a value with fields over the file. `null` takes a key away |
| `with_style(options)` | How new parts are written, with the [settings for writing](#settings-for-writing) |

Before a change is given back, the new text is read again. When it wouldn't say what you asked for, you get a failure and no broken file.

One of several sections with the same name comes from `sections_called`, and has the same functions:

```binx
let vpn = ini.open("[peer]\nip = 10.0.0.1\n\n[peer]\nip = 10.0.0.2\n")
print(vpn.sections_called("peer")[1].set("ip", "10.0.0.9").text() == "[peer]\nip = 10.0.0.1\n\n[peer]\nip = 10.0.0.9\n")   // true
```

## Writing

```binx
type Server {
  port: Int
  cafes: List[String]
}

type App {
  city: String
  server: Server
}

let text = ini.encode(App("Montreal", Server(8080, ["Plateau", "Laval"])))
print(text == "city = Montreal\n\n[server]\nport = 8080\ncafes = Plateau, Laval\n")    // true
```

| Function | Writes |
|---|---|
| `ini.encode(value)`, `ini.encode_with(value, options)` | A type of yours, or a Map. Fields marked `#[Sensitive]` are written `[hidden]` |
| `ini.write(tree)`, `ini.write_with(tree, options)` | A `jsonvalue.Value` |
| `ini.from_json(text)` | JSON text |

### Settings for writing

`ini.WriteOptions(rules: ini.options(ini.Git))` writes a file for Git. The other settings:

| | | |
|---|---|---|
| `rules` | `ini.Options()` | How the file will be read |
| `spaces` | `true` | Around the `=` |
| `align` | `false` | The `=` of a section under each other |
| `blank_lines`, `indent` | `true`, `0` | An empty line before each section, and spaces before its keys |
| `crlf` | `false` | Lines that end as on Windows |
| `quote_all` | `false` | Quotes around every text |
| `lists` | `ini.Joined` | `a, b, c` on one line, or `ini.Repeated`: a line for each. For PHP always `key[] = a` |
| `ascii` | `false` | `\u00e9` for `é`, in `.properties` |
| `sort_keys` | `false` | In alphabetical order |
| `comments` | `{}` | By path: `{"server.port": "behind the proxy"}` |
| `skip_empty` | `false` | Leaves out what is `""` or `[]` |
| `dashes`, `rename` | `false`, `{}` | As for reading, the other way around |

A value gets quotes or escapes when it needs them. What a dialect has no way to say is refused: Python has no way to keep a space at the end of a value, for example.

## When something is wrong

A failure is `Invalid`, and its message starts with the place. `ini.explain` shows the line:

```binx
type Server {
  port: Int
  ssl: Bool
}

let text = "port = 80a\nssl = maybe\n"
let s: Server = ini.read(text) catch e {
  print(ini.explain(text, e).split("\n")[0])      // line 1, column 8: `port` must be a whole number, and it is `80a`
  return
}
print(s.port)
```

All of it is:

```text
line 1, column 8: `port` must be a whole number, and it is `80a`
  |
1 | port = 80a
  |        ^

line 2, column 7: `ssl` must be true or false, and it is `maybe`
  |
2 | ssl = maybe
  |       ^
```

`e.fields` has the same for programs: `line`, `column` and `message`, then `line_2`, `column_2`, `message_2`, and `count`. A column counts characters, from 1.

## Files that aren't UTF-8

A BinX `String` is always UTF-8. For the bytes of a file:

| | |
|---|---|
| `ini.text_of(bytes)` | UTF-8, or the UTF-16 that Windows writes, which starts with a mark. For other bytes a failure with the line |
| `ini.text_of_latin1(bytes)` | ISO-8859-1, as `.properties` were for Java up to 8 |

`text_of` takes what `fs.read_bytes(path)` gives. Dialects and settings then see the same text for all of them.

## Hostile files

A file from a visitor can't stop your program, nor take much time or memory:

- The time grows with the size of the file, and not faster. `tests/hostile_test.bx` has the files made to break that.
- `max_size` (64 MB) is the largest text, `max_depth` (32) how deep sections and values go inside each other, and `max_inside` (16 MB) how much text the [values inside values](#values-inside-values) give together.
- Nothing in a file reaches your environment, your constants or another file, unless you put it in `names` or `constants`.

## Compared with Go, Rust and PHP

| | ini | Go: ini.v1, properties | Rust: rust-ini, configparser, java-properties | PHP |
|---|---|---|---|---|
| Fills your own type | yes | yes | no | no |
| Says every wrong value at once | yes | no: the first one, and in ini.v1 only with `StrictMapTo` | no | no |
| Line and column of a mistake | both | no in ini.v1, the line in properties | both in rust-ini, the line in the others | the line, in a warning |
| Sections inside sections, with inherited keys | yes | ini.v1 | no | no |
| A key several times | yes | ini.v1 | rust-ini | `a[] =` |
| Values of several lines | `"""`, `` ` ``, `\`, indented | the same | `\` in java-properties, indented in configparser | in quotes |
| Values inside values | `%(a)s`, `${a}`, `${b:a}` | `%(a)s` in ini.v1, `${a}` in properties | no | `${a}` from its settings |
| ... that go in circles | a failure that shows them | ini.v1 leaves `%(b)s` in the value, properties fails | | |
| ... with a limit on their text | yes | properties | | |
| Reads as PHP, as Python, as Git | yes, checked against each | `%(a)s` and indented lines | no | as itself |
| Changes a file | the rest stays byte for byte | writes it all again: comments stay, spaces and empty lines don't | writes it all again, without comments | no |
| Several files, one over the other | `merge`, `read_over` | yes | configparser | no |
| Reads files and URLs itself | no: `fs.read` | yes | files | files |

If you come from there:

| There | Here |
|---|---|
| `parse_ini_string($s, true)`, `INI_SCANNER_TYPED` | `ini.parse_with(s, ini.options(ini.Php))`, `ini.PhpTyped` |
| `ini.Load(data)`, `cfg.Section("a").Key("b").String()` | `ini.open(text)`, `doc.section("a").get("b")` |
| `cfg.MapTo(&v)`, `ini.ReflectFrom(cfg, &v)` | `ini.read(text)`, `ini.encode(v)` |
| `MustInt(80)`, `InInt`, `RangeInt` | `k.int() ?? 80`; an enum, or a check of your own |
| `ShadowLoad`, `ValueWithShadows()` | `twice: ini.AllCount`, `s.all(key)` |
| `AllowBooleanKeys`, `UnparseableSections`, `Insensitive` | `bare_keys`, `text_sections`, `any_case_keys` and `any_case_sections` |
| `NameMapper`, `SnackCase` | `dashes`, `rename` |
| `properties.LoadString(s)`, `p.GetString(k, d)`, `FilterStripPrefix` | `ini.open_with(text, ini.options(ini.Properties))`, `doc.get(k) ?? d`, a field with fields |
| `Ini::load_from_str(s)`, `get_from(Some("a"), "b")` | `ini.open(text)`, `doc.section("a").get("b")` |

## Speed

The same files in the three languages, on an Apple M1 with macOS. "Tuned" is `binx build --unchecked`. Four runs of each, taking turns, the best one kept: `bench/run.sh`. Other programs were running, on 8 cores (a load of about 7).

| µs | ini | ini (tuned) | Go | Rust |
|---|---|---|---|---|
| reading 9 lines and asking one value | 3.8 | 3.7 | 2.3 | 1.9 |
| the same 9 lines into a type | 6.6 | 6.6 | 3.4 | - |
| reading 10,000 keys in 500 sections | 2,670 | 2,550 | 2,750 | 3,020 |
| the same, and asking each value | 3,950 | 3,820 | 3,010 | 3,710 |
| asking one value of 10,000 | 0.16 | 0.16 | 0.11 | 0.10 |
| writing 10,000 keys | 3,760 | 3,770 | 1,200 | 1,270 |
| reading 10,000 lines of `.properties` | 3,110 | 3,040 | 10,160 | 16,420 |
| asking one of those | 0.14 | 0.14 | 0.09 | 0.05 |

Go 1.25.4 has ini.v1 1.68.0 and properties 1.19.0. Rust 1.100.1 has rust-ini 0.21.3, configparser 3.3.1 (the faster of the two for 10,000 keys) and java-properties 2.0.0. All gave the same answers.

- **Large files** are read as fast as in Go and Rust, and `.properties` three to five times as fast.
- **Small files take one and a half to two times as long.** Looking names up needs a few lists and maps for each file, whatever its size.
- **Writing takes three times as long.** A key takes 0.4 µs, most of it to make room for small texts. A value with odd signs in it takes about 3 µs: it's written, read back, and compared.

## Limits

- **It reads and writes text, not files**: `fs.read` and `fs.write` do that, so the package needs no permission. Go's packages also fetch URLs.
- **PHP, where it differs on purpose.** An open quote that never closes is a failure here; PHP leaves out the rest of the file without a word. `[name]` may have spaces before it. A `$` at the end of a value is only a `$`; PHP then takes the end of the line into the value. A list before any section stays outside the sections.
- **`include` of Git and of MySQL is an ordinary key.** Read the other file, and put it over the first one with `merge`.
- **Git from 2.45 keeps a tab inside a value**, and older ones make it a space. Here it stays.
- **A comment is one of the signs in `comments`**, so words like `REM` aren't.
- **A document doesn't change: each change makes a new one**, and reads all of the text again to be sure of it. For 10,000 keys that is about 3 ms a change. To write thousands of values, use `merge` once or `ini.write`.
- **Values are texts.** `count = 007` into an `Int` is 7, and into a `String` it's `007`.

## Tests

`./test.sh` runs the tests and requires every line of the package to run. Some of what they do:

- **PHP 8.5**: 3,614 files in its three modes, with what `parse_ini_string` gives for each.
- **Python 3.15**: 3,347 files against `configparser`, with both kinds of values inside values.
- **Git 2.39**: 1,343 files against `git config --list`.
- **Java 21**: 5,021 texts against `java.util.Properties`.
- **Random changes** in every dialect, to see that the rest of the file stays, and random values written and read again.

The programs in `tools/compare` make more of them.

## License

[Apache License, Version 2.0](LICENSE). [NOTICE](NOTICE) names what was made from the work of others.
