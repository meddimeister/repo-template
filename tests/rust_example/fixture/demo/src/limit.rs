//! Upper bounds for parsed numbers.
//!
//! Unit: UNIT-DEMO-LIMIT

/// An upper bound; zero means unbounded.
#[derive(Debug, Clone, Copy)]
pub struct Limit(pub u32);

impl Limit {
    /// True when a value is within the bound.
    ///
    /// Implements: MIT-DEMO-BOUND
    #[must_use]
    pub fn allows(self, value: u32) -> bool {
        self.0 == 0 || value <= self.0
    }
}

#[cfg(test)]
mod tests {
    use super::Limit;

    /// Verifies: UNIT-DEMO-LIMIT, MIT-DEMO-BOUND
    #[test]
    fn bounds() {
        assert!(Limit(10).allows(10));
        assert!(!Limit(10).allows(11));
        assert!(Limit(0).allows(u32::MAX));
    }
}
