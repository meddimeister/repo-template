//! Parses text into bounded numbers.
//!
//! Unit: UNIT-DEMO-PARSER

use crate::limit::Limit;

/// Parses a number and checks it against a limit; `None` when it is no
/// number or out of bounds.
///
/// Implements: CTRL-DEMO-INPUT
#[must_use]
pub fn parse(text: &str, limit: Limit) -> Option<u32> {
    let value: u32 = text.trim().parse().ok()?;
    limit.allows(value).then_some(value)
}

#[cfg(test)]
mod tests {
    use super::{Limit, parse};

    /// Verifies: UNIT-DEMO-PARSER, CTRL-DEMO-INPUT
    #[test]
    fn parses_numbers_in_bounds() {
        assert_eq!(parse(" 4 ", Limit(10)), Some(4));
        assert_eq!(parse("40", Limit(10)), None);
        assert_eq!(parse("four", Limit(10)), None);
    }
}
