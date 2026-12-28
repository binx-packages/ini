<?php
/*
  What PHP itself makes of thousands of small files, for tests/programs_test.bx:

    env -i PATH="$PATH" ALPHA=one BETA="two words" php -n tools/compare/php.php > tests/data/php.txt

  A line for each: the text, and what the three modes give, as JSON. `false` is a
  file that PHP refuses. A `$` at the end of a word isn't among them: PHP takes the
  end of the line into the value then. Nor are `[]`, which is a section without a name
  for PHP and here what stands before the first one, and a `[name]` after spaces,
  which PHP refuses.
*/
error_reporting(0);
mt_srand(7);

function shown(string $text, int $mode): mixed
{
    $got = parse_ini_string($text, true, $mode);
    if ($got === false) {
        return false;
    }
    $out = new stdClass;
    foreach ($got as $key => $value) {
        // A section is an object, also when it's empty. A list is told apart by its place.
        $out->{(string) $key} = is_array($value) && in_array((string) $key, $GLOBALS['names'], true) ? (object) $value : $value;
    }
    return $out;
}

function line(string $text): void
{
    $results = [];
    foreach ([INI_SCANNER_NORMAL, INI_SCANNER_RAW, INI_SCANNER_TYPED] as $mode) {
        // The names of its sections, to know them from lists.
        $GLOBALS['names'] = [];
        preg_match_all('/^[ \t]*\[([^\]]*)\]/m', $text, $found);
        foreach ($found[1] as $name) {
            array_push($GLOBALS['names'], $name, trim($name, "'\""), str_replace(['"', ' ', '${ALPHA}'], ['', '', 'one'], $name));
        }
        $results[] = shown($text, $mode);
    }
    $flags = JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION;
    echo json_encode([$text, ...$results], $flags), "\n";
}

$values = [
    '', 'word', 'two words', 'on', 'Off', 'YES', 'no', 'none', 'null', 'NULL', 'true', 'false', 'true x', 'x on', 'on|1',
    '5', '-5', '007', '1.50', '-1.5', '.5', '5.', '1e3', '0x1A', '+5', '9999999999999999999', '1 2',
    '"quoted"', '"a;b"', '"a=b"', '"a\"b"', '"a\\\\b"', '"a\\nb"', "\"it\\'s\"", '"C:\\dir\\"', "'single'", "'a;b'", "'a\"b'", "'a\\'",
    'a"b"c', 'a "b" c', '"a" b', '"a" "b"', "'a' 'b'", "'a''b'", '"5"', '"on"', '"', "'", 'a"b', '""', '"" ""',
    '1|2', '5 & ~1', '!1', '!0', '(1|2)&3', '3^1', '~', '|1', '1|', '((1))', 'foo|1', "'7' | 8", 'E_ALL & ~E_NOTICE', 'E_ALL', 'E_ALLOW',
    '${ALPHA}', 'x${BETA}y', '"${ALPHA}!"', '${NOPE}', '${NOPE:-other}', '${ALPHA:-other}', '${NOPE:-"a b"}', '${NOPE:-${ALPHA}}', '${', '${ALPHA', '${}', '$x', 'a$b', '"$x"', '"${NOPE:-a b}"',
    'a;b', 'a ; b', '# a', 'a#b', 'C:\\dir\\', 'a\\nb', '{x}', '[x]', 'a]', 'x=y', '=', 'a,b', 'a:b', "tab\there", 'é à', '日本', 'a!b', 'a~b', 'http://a.ca/?b', '%(x)s', "\"two\nlines\"", "'two\nlines'",
];
$keys = [
    'key', 'a.b', 'a-b', 'two words', ' key', "\tkey", 'key ', '1', '01', 'é', 'on', ' on', 'null', 'None', '#key', '-', "'key'", 'a:b', 'a,b', 'a/b', '"key"', 'a{b', '', 'a$b', '@',
    'list[]', 'list[]', 'list[x]', 'list[1]', 'list[0]', 'list["y"]', "list['z']", 'list[ x ]', 'list[x', 'list[][]', 'list[a b]', 'list[E_ALL]', 'list[${ALPHA}]', ' list[]', 'list []', 'list[-1]', 'list[01]',
];
$sections = [
    '[one]', '[two words]', '[ one ]', '["one"]', "['two']", '[one', '[a.b]', '[one] key=5', '[one] ; c', '[1]', '[é]', '[one]]', '[on]', '[${ALPHA}]', '["x" y]', '[E_ALL]', '[one:two]', '[a;b]', "\t[one]", '[a"b"]',
];
$others = ['', '; a comment', '  ; another', '# not one', ' ', 'word', 'two words', ']', '"x"', "\t", 'key;x', 'a b ; c'];

// Each piece alone, then together.
foreach ($values as $v) {
    line("key = $v");
    line("key=$v\n");
    line("key = $v ; c\nb = 1\n");
    line("  key   =   $v  \r\nb = 1\r\n");
}
foreach ($keys as $k) {
    line("$k = 1\n");
    line("$k=on\n$k = x\n");
    line("$k\n");
}
foreach ($sections as $s) {
    line("$s\nkey = 1\n");
    line("top = 1\n$s\nkey = 1\n$s\nother = 2\n");
    line("$s");
}
foreach ($others as $o) {
    line("a = 1\n$o\nb = 2\n");
}
for ($i = 0; $i < 3000; $i++) {
    $text = '';
    for ($k = mt_rand(1, 6); $k > 0; $k--) {
        $kind = mt_rand(0, 9);
        if ($kind < 2) {
            $text .= $sections[array_rand($sections)];
        } elseif ($kind < 3) {
            $text .= $others[array_rand($others)];
        } else {
            $text .= $keys[array_rand($keys)] . [' = ', '=', "\t= ", '  =  '][mt_rand(0, 3)] . $values[array_rand($values)] . (mt_rand(0, 4) == 0 ? ' ; c' : '');
        }
        $text .= mt_rand(0, 9) == 0 ? "\r\n" : ($k == 1 && mt_rand(0, 2) == 0 ? '' : "\n");
    }
    line($text);
}
