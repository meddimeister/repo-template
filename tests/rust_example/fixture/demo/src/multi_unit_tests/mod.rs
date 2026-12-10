//! Multi-unit tests: the parser with the limit.

use crate::limit::Limit;
use crate::parser::parse;

/// Verifies: COMP-DEMO
#[test]
fn unbounded_parse() {
    assert_eq!(parse("4000000000", Limit(0)), Some(4_000_000_000));
}
