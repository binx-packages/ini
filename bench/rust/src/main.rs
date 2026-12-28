// The same work as bench/speed.bx, with rust-ini, configparser and java-properties.
// None of them fills a type: that line is missing here.
use std::fmt::Write;
use std::time::Instant;

const SMALL: &str = "app = shop\n\n; where the orders are\n[database]\nhost = db.example.ca\nport = 5432\nname = orders\nssl = true\ntimeout = 2.5\n";

fn show(name: &str, per: u32, turns: u32, mut work: impl FnMut() -> usize) {
    let mut best = u128::MAX;
    let mut sum = 0;
    for _ in 0..turns {
        let start = Instant::now();
        sum = std::hint::black_box(work());
        best = best.min(start.elapsed().as_nanos());
    }
    println!("{name}\t{:.2}\t{sum}", best as f64 / per as f64 / 1000.0);
}

fn main() {
    let (mut big, mut props) = (String::new(), String::new());
    for s in 0..500 {
        write!(big, "; about section {s}\n[section{s}]\n").unwrap();
        writeln!(props, "# about section {s}").unwrap();
        for k in 0..20 {
            writeln!(big, "key{k} = the value {} of this key", s * k).unwrap();
            writeln!(props, "section{s}.key{k}=the value {} of caf\\u00e9", s * k).unwrap();
        }
        big.push('\n');
    }
    let doc = ini::Ini::load_from_str(&big).unwrap();
    let jdoc = java_properties::read(props.as_bytes()).unwrap();

    show("read a small file and one value", 1000, 20, || {
        (0..1000).map(|_| ini::Ini::load_from_str(SMALL).unwrap().get_from(Some("database"), "host").unwrap().len()).sum()
    });
    show("read a small file and one value (configparser)", 1000, 20, || {
        (0..1000)
            .map(|_| {
                let mut c = configparser::ini::Ini::new();
                c.read(SMALL.to_string()).unwrap();
                c.get("database", "host").unwrap().len()
            })
            .sum()
    });
    show("read 10,000 keys", 1, 15, || ini::Ini::load_from_str(&big).unwrap().section(Some("section499")).unwrap().len());
    show("read 10,000 keys (configparser)", 1, 15, || {
        let mut c = configparser::ini::Ini::new();
        c.read(big.clone()).unwrap();
        c.get_map_ref()["section499"].len()
    });
    show("read 10,000 keys and ask them all", 1, 15, || {
        let d = ini::Ini::load_from_str(&big).unwrap();
        d.iter().flat_map(|(_, p)| p.iter().map(|(_, v)| v.len())).sum()
    });
    show("ask one value of 10,000", 1000, 20, || {
        (0..1000).map(|i| doc.get_from(Some(format!("section{}", i % 500)), "key7").unwrap().len()).sum()
    });
    show("write 10,000 keys", 1, 15, || {
        let mut out = Vec::new();
        doc.write_to_opt(&mut out, ini::WriteOption { kv_separator: " = ", ..Default::default() }).unwrap();
        out.len()
    });
    show("read 10,000 properties", 1, 15, || java_properties::read(props.as_bytes()).unwrap()["section499.key19"].len());
    show("ask one property of 10,000", 1000, 20, || {
        (0..1000).map(|i| jdoc[&format!("section{}.key7", i % 500)].len()).sum()
    });
}
