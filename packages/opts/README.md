# opts

Parse options from a slice of strings. The parser is independent of
the process environment and file system. It leaves defaults, numeric
validation, usage text and subcommand selection to the application.

[API reference](https://sstadick.github.io/bloodverse/api.html#opts) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/opts.zip)

```blood
namespace example

pub fn main() -> u8 {
    let parser = opts.Parser.new([
        opts.Spec { name: "verbose", short: 'v' },
        opts.Spec { name: "output", short: 'o', value: true }
    ])
    let args: [str; 2] = ["-voout.tsv", "input.tsv"]
    let count: u64 = 0
    loop {
        let item = parser.next(args) ?? return 1
        let .Some(token) = item else { break }
        if token.name == "output" { assert token.value == "out.tsv" }
        if token.name.is_empty() { assert token.value == "input.tsv" }
        count += 1
    }
    assert count == 3
    0
}
```

Pass a unique long name and optional ASCII short byte for each
`Spec`. Use `value: true` when the option takes a nonempty argument.
Give `next` the same argument slice each time, with any command name
already removed. Tokens come back in input order, including repeated
switches and positionals. Stop at `None` or the first error.

- `--name=value`, `--name value`, `-ovalue`, `-o=value` and `-o value`
  are equivalent for a valued option. A value starting with a dash must
  use the attached spelling, except for a lone `-`.
- In a cluster like `-vvofile`, the first valued option takes the rest
  of the cluster. Switches take no arguments.
- `--` ends option handling. A lone `-` is a positional.
- An unknown option, a repeated valued option or a missing value
  produces `opts.Error` with a printable `message`.

See the [parser tests](parser_tests.blood) for examples of valid arguments
and error messages.
