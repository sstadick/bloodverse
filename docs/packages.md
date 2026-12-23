# Use a package

Choose a [package](../README.md#packages) and open **Download workspace**
in its guide. Unzip it and open the included README for the exact run
command. The workspace includes the package, its dependencies and an app.
A [Blood installation](../README.md#get-started) is enough to run the
example. Examples that read binary streams include tiny synthetic inputs.
Each workspace is independent of the Bloodverse checkout.

## Start with an example

The [`io` workspace](https://sstadick.github.io/bloodverse/downloads/io.zip)
contains `io` and `bstr`. The example echoes input one line at a time.

```sh
unzip -q io.zip
cd io-example
printf 'one\ntwo\n' | blood run --release example.main
blood test --release
```

Edit `app/main.blood` to try the API. The local `app/package.blood` lists
the libraries and capabilities. The `packages/` directories contain the
sources, tests, guides and licenses.

## Combine packages from a checkout

Run the [workspace generator](../tools/standalone.py) from the repository
root with Python 3.10 or later. The first package supplies the example.
Repeat `--with` to include more dependencies.

```sh
python3 tools/standalone.py io ../line-demo --with tsv --with opts
cd ../line-demo
printf 'one\ntwo\n' | blood run --release example.main
blood test --release
```

The destination must be new. The generator reads the manifests through
`blood pkg info` and copies shared dependencies once. The copies are
ordinary files. Changes in one workspace stay local to that workspace.

## Add a dependency to an existing app

For [`bstr`](../packages/bstr/README.md), copy `packages/bstr` into your
workspace. Preserve each package directory name so relative dependency paths
work. If your package uses other libraries, copy the entire `packages/`
directory from the downloaded example.

In `workspace.blood`, include your app and the package directories.

```blood
Workspace {
    members: ["app", "packages/*"]
    toolchain: "0.0.19"
}
```

Name the dependency in `app/package.blood`.

```blood
Package {
    name: "example"
    entry: "example.main"
    deps: [Dep { name: "bstr" }]
}
```

Save this as `app/main.blood` and run `blood run --release example.main`.

```blood
namespace example

pub fn main() {
    let data = b"port=8080"
    let .Some(pair) = bstr.split_once_str(data, "=") else { return }
    let (key, value) = pair
    assert bstr.equal(key, "port")
    assert (bstr.parse_u64(value) ?? 0) == 8080
}
```

## Capabilities

`bstr` needs no host capabilities. For [`io`](../packages/io/README.md),
declare `.Fs` and `.Stdio` on the app and its dependency, as in the
[line filter manifest](../examples/lines/package.blood). For packages
using the task pool, include `.Scheduler` as well. The optional
[`cramextras`](../packages/cramextras/README.md) adapter requires
`allow_ffi: true` on its dependency.

The manifest in each example workspace shows the exact declarations
for that package. To inspect a local package directly, run
`blood pkg info io --json` or `blood map --sig --docs packages/io`.
