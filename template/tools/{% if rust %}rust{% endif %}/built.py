"""Passes once its inputs are built: for checks that run while building.

rustdoc fails the build on a broken link, so a test that depends on the API
documentation fails exactly then.
"""

print("Built and checked: the API documentation")
