"""Former home of public(), kept because project.bzl loads it from here.

project.bzl is written once and never updated by the template, so this file
stays. public() itself is in //tools/public:defs.bzl.
"""

load("//tools/public:defs.bzl", _public = "public")

public = _public
