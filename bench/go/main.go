// The same work as bench/speed.bx, with gopkg.in/ini.v1 and magiconair/properties.
package main

import (
	"bytes"
	"fmt"
	"strings"
	"time"

	"github.com/magiconair/properties"
	"gopkg.in/ini.v1"
)

type Database struct {
	Host    string  `ini:"host"`
	Port    int     `ini:"port"`
	Name    string  `ini:"name"`
	Ssl     bool    `ini:"ssl"`
	Timeout float64 `ini:"timeout"`
}

type Settings struct {
	App      string   `ini:"app"`
	Database Database `ini:"database"`
}

const small = "app = shop\n\n; where the orders are\n[database]\nhost = db.example.ca\nport = 5432\nname = orders\nssl = true\ntimeout = 2.5\n"

func show(name string, per int, turns int, work func() int) {
	best := time.Duration(1 << 62)
	sum := 0
	for range turns {
		start := time.Now()
		sum = work()
		best = min(best, time.Since(start))
	}
	fmt.Printf("%s\t%.2f\t%d\n", name, float64(best.Nanoseconds())/float64(per)/1000, sum)
}

func must[T any](got T, err error) T {
	if err != nil {
		panic(err)
	}
	return got
}

func main() {
	var b, p strings.Builder
	for s := range 500 {
		fmt.Fprintf(&b, "; about section %d\n[section%d]\n", s, s)
		fmt.Fprintf(&p, "# about section %d\n", s)
		for k := range 20 {
			fmt.Fprintf(&b, "key%d = the value %d of this key\n", k, s*k)
			fmt.Fprintf(&p, "section%d.key%d=the value %d of caf\\u00e9\n", s, k, s*k)
		}
		b.WriteString("\n")
	}
	big, props := []byte(b.String()), []byte(p.String())
	ini.PrettyFormat = false
	ini.PrettyEqual = true
	doc := must(ini.Load(big))
	plain := must(ini.Load(big))
	for _, s := range plain.Sections() {
		s.Comment = ""
	}
	jdoc := must(properties.Load(props, properties.UTF8))
	one := []byte(small)

	show("read a small file and one value", 1000, 20, func() int {
		sum := 0
		for range 1000 {
			sum += len(must(ini.Load(one)).Section("database").Key("host").String())
		}
		return sum
	})
	show("fill a type from a small file", 1000, 20, func() int {
		sum := 0
		for range 1000 {
			var s Settings
			if err := ini.MapTo(&s, one); err != nil {
				panic(err)
			}
			sum += s.Database.Port
		}
		return sum
	})
	show("read 10,000 keys", 1, 15, func() int { return len(must(ini.Load(big)).Section("section499").Keys()) })
	show("read 10,000 keys and ask them all", 1, 15, func() int {
		sum := 0
		for _, s := range must(ini.Load(big)).Sections() {
			for _, k := range s.Keys() {
				sum += len(k.String())
			}
		}
		return sum
	})
	show("ask one value of 10,000", 1000, 20, func() int {
		sum := 0
		for i := range 1000 {
			sum += len(doc.Section(fmt.Sprintf("section%d", i%500)).Key("key7").String())
		}
		return sum
	})
	show("write 10,000 keys", 1, 15, func() int {
		var out bytes.Buffer
		must(plain.WriteTo(&out))
		return out.Len()
	})
	show("read 10,000 properties", 1, 15, func() int {
		v, _ := must(properties.Load(props, properties.UTF8)).Get("section499.key19")
		return len(v)
	})
	show("ask one property of 10,000", 1000, 20, func() int {
		sum := 0
		for i := range 1000 {
			v, _ := jdoc.Get(fmt.Sprintf("section%d.key7", i%500))
			sum += len(v)
		}
		return sum
	})
}
