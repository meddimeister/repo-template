//! Component tests of the demo API.

use demo::limit::Limit;
use demo::parser::parse;

/// Verifies: COMP-DEMO, MIT-DEMO-BOUND
#[test]
fn rejects_out_of_bounds() {
    assert_eq!(parse("11", Limit(10)), None);
}
