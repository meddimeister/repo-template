"""Former home of public(), kept for project.bzl files written before tools/api.

project.bzl is written once and never updated by the template, so this file
stays. Load public() from //tools/api:defs.bzl, the template's API for the
project; //:docs.check notes loads from here.
"""

load("//tools/public:defs.bzl", _public = "public")

public = _public
