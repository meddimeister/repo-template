//! Integration test: the demo program as a user runs it.

use std::process::Command;

/// The demo program in the test's runfiles.
fn program() -> Command {
    Command::new("demo/demo.program")
}

/// Verifies: REQ-DEMO-PARSE
#[test]
fn prints_a_number_in_bounds() {
    let output = program().arg("42").output().expect("runs");
    assert!(output.status.success());
    assert_eq!(String::from_utf8_lossy(&output.stdout).trim(), "42");
}

/// Verifies: REQ-DEMO-PARSE
#[test]
fn fails_out_of_bounds() {
    let output = program().arg("420").output().expect("runs");
    assert!(!output.status.success());
}
