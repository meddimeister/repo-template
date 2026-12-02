"""Make typsphinx's PDF output byte-for-byte reproducible.

Typst stamps every PDF with the current time (CreationDate/ModDate and the
XMP metadata). typsphinx calls typst.compile() without a timestamp, and
typst-py does not read SOURCE_DATE_EPOCH itself, so this extension wraps
typst.compile() to pass a fixed one: SOURCE_DATE_EPOCH, or 1980-01-01 if
that is unset. Identical sources then produce an identical PDF, which Bazel
can cache.
"""

import functools
import os


def _pin_timestamp(app):
    if app.builder.name != "typstpdf":
        return
    import typst

    if getattr(typst.compile, "_reproducible", False):
        return
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "315532800"))
    original = typst.compile

    @functools.wraps(original)
    def compile_with_fixed_timestamp(*args, **kwargs):
        kwargs.setdefault("timestamp", epoch)
        return original(*args, **kwargs)

    compile_with_fixed_timestamp._reproducible = True
    typst.compile = compile_with_fixed_timestamp


def setup(app):
    app.connect("builder-inited", _pin_timestamp)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
