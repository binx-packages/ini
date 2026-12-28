/*
  What java.util.Properties makes of small files, for tests/programs_test.bx:

    java -Dfile.encoding=UTF-8 tools/compare/Java.java > tests/data/java.txt

  Two lines for each: the text, and its keys and values, all with the signs that
  aren't plain ASCII as \\uXXXX, between quotes. A file that Java refuses has
  `refused`.
*/
import java.io.StringReader;
import java.util.*;

public class Java {
    static final String[] PIECES = {
        "a", "b", "key", "value", " ", "  ", "\t", "\f", "=", ":", " = ", "\n", "\n", "\r\n", "\r", "\\\n", "\\\r\n", "\\\n   ", "\\\r", "\\", "\\\\", "\\n", "\\t", "\\r", "\\f", "\\=", "\\:", "\\ ", "\\#",
        "\\u00e9", "\\u00E9", "\\ud83d\\ude00", "\\u12", "\\q", "#", "!", "é", "日", "\"", "'", ".", "\n#", "\n !",
    };

    static String quoted(String s) {
        StringBuilder out = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            if (c < 32 || c > 126 || c == '"' || c == '\\') {
                out.append(String.format("\\u%04x", (int) c));
            } else {
                out.append(c);
            }
        }
        return out.append('"').toString();
    }

    static void show(String text) {
        // The order of the file, which Properties doesn't keep: sorted instead.
        Properties p = new Properties();
        String result;
        try {
            p.load(new StringReader(text));
            StringBuilder out = new StringBuilder("{");
            for (String name : new TreeSet<>(p.stringPropertyNames())) {
                out.append(out.length() > 1 ? "," : "").append(quoted(name)).append(":").append(quoted(p.getProperty(name)));
            }
            result = out.append("}").toString();
        } catch (Exception e) {
            result = "refused";
        }
        System.out.println(quoted(text) + "\n" + result);
    }

    public static void main(String[] args) {
        for (String a : PIECES) {
            show(a);
            show("key = " + a);
            show("key" + a + "value\nlast=1");
            show(a + "key=value");
            for (String b : PIECES) {
                show("k" + a + b + "v");
            }
        }
        Random random = new Random(7);
        for (int i = 0; i < 3000; i++) {
            StringBuilder text = new StringBuilder();
            for (int k = random.nextInt(14); k >= 0; k--) {
                text.append(PIECES[random.nextInt(PIECES.length)]);
            }
            show(text.toString());
        }
    }
}
