//! The demo program: parses its argument against a limit of 100.

use std::io::Write as _;
use std::process::ExitCode;

use demo::limit::Limit;
use demo::parser::parse;

/// Prints the parsed argument, or fails.
fn main() -> ExitCode {
    let argument = std::env::args().nth(1).unwrap_or_default();
    let parsed = parse(&argument, Limit(100));
    let written = parsed.map(|value| writeln!(std::io::stdout(), "{value}"));
    if matches!(written, Some(Ok(()))) {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    }
}
