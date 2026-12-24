# Stoic: Proving Panic Freedom for the Asterinas Kernel

A design document, backed by prototypes, for formally proving that the
[Asterinas](https://github.com/asterinas/asterinas) kernel never panics.

It is a design and a feasibility study. No part of the kernel has been verified.
The front page of the book says what the prototypes showed and what they did not.

## Layout

| Path | Content |
|---|---|
| `src/` | the book (mdBook): motivation, background, design overview, detailed design, discussions, appendix |
| `prototypes/` | the experiments the book reports: scripts, patches against the kernel, logs, and results |
| `tools/` | scripts that generate the data-driven parts of the book and check its links |

Start with `src/README.md`, or build the book.

## Building the book

Requires [mdBook](https://rust-lang.github.io/mdBook/) and
[mdbook-mermaid](https://github.com/badboy/mdbook-mermaid).

```sh
python3 tools/gen_includes.py     # regenerate tables from prototype results
mdbook build                      # output in book/
python3 tools/check_links.py      # internal links, anchors, includes
mdbook serve                      # live preview
```

## Kernel version

The experiments were run against Asterinas at commit `b995536e3`. Paths such as
`kernel/core/src/...` in the book refer to that tree. The kernel sources are not part of
this repository; the prototypes contain patches and logs, and
`src/appendix/reproduce.md` says how to re-run them.
