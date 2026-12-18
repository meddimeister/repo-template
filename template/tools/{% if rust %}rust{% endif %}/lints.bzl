"""The rule set for safe Rust: rustc lints and clippy lints, every one an error.

Derived from the MISRA guidance for Rust (MISRA C:2025 Addendum 6) and the
Safety-Critical Rust Coding Guidelines, as far as clippy and rustc can check
them. Grouped by the fault class they prevent. A lint may be allowed only at
the place of use, with #[expect(<lint>, reason = "<ID>: ...")] naming the
safety- or security-analysis item that justifies it (tools/rust/check.py
checks the reason); #[allow] is rejected (clippy::allow_attributes).

Both go on the clippy run of every Rust target (defs.bzl); the clippy check
of //:rust.quality fails on a finding in a component at quality level
production and reports the findings of one in development.
"""

RUSTC_LINTS = [
    # Every warning is an error.
    "-Dwarnings",
    # Unsafe code only where justified (#[expect(unsafe_code, reason = ...)]).
    "-Dunsafe_code",
    "-Dunsafe_op_in_unsafe_fn",
    # Every item documented, public or private (API documentation).
    "-Dmissing_docs",
    "-Dmissing_debug_implementations",
    "-Drustdoc::broken_intra_doc_links",
    # Explicit, unambiguous code.
    "-Drust_2018_idioms",
    "-Dtrivial_casts",
    "-Dtrivial_numeric_casts",
    "-Dunused_qualifications",
    "-Dunused_results",
    "-Dunused_lifetimes",
    "-Dunreachable_pub",
    "-Dnon_ascii_idents",
    "-Dmeta_variable_misuse",
]

CLIPPY_LINTS = [
    # The default and pedantic groups: correctness, suspicious code, style,
    # complexity, performance and the stricter pedantic checks.
    "-Dclippy::all",
    "-Dclippy::pedantic",
    # Lint attributes: expect with a reason only (the reason is traced).
    "-Dclippy::allow_attributes",
    "-Dclippy::allow_attributes_without_reason",
    # Documentation of every item, and of every unsafe block; the rustdoc
    # sections Errors, Panics and Safety where a function can fail, panic
    # or is unsafe (private ones too: clippy.toml), as the Rust API
    # guidelines and the Linux kernel's Rust guidelines ask.
    "-Dclippy::missing_docs_in_private_items",
    "-Dclippy::undocumented_unsafe_blocks",
    "-Dclippy::multiple_unsafe_ops_per_block",
    "-Dclippy::missing_safety_doc",
    "-Dclippy::missing_errors_doc",
    "-Dclippy::missing_panics_doc",
    # The first paragraph is one short summary sentence.
    "-Dclippy::too_long_first_doc_paragraph",
    # No panics outside tests: errors are values (MISRA: no abnormal termination).
    "-Dclippy::unwrap_used",
    "-Dclippy::expect_used",
    "-Dclippy::panic",
    "-Dclippy::panic_in_result_fn",
    "-Dclippy::unwrap_in_result",
    "-Dclippy::todo",
    "-Dclippy::unimplemented",
    "-Dclippy::unreachable",
    "-Dclippy::exit",
    "-Dclippy::indexing_slicing",
    "-Dclippy::string_slice",
    "-Dclippy::get_unwrap",
    # Arithmetic and conversions: no overflow, truncation or precision loss
    # (MISRA: essential type model).
    "-Dclippy::arithmetic_side_effects",
    "-Dclippy::as_conversions",
    "-Dclippy::cast_possible_truncation",
    "-Dclippy::cast_possible_wrap",
    "-Dclippy::cast_sign_loss",
    "-Dclippy::cast_precision_loss",
    "-Dclippy::integer_division",
    "-Dclippy::lossy_float_literal",
    "-Dclippy::float_cmp",
    "-Dclippy::default_numeric_fallback",
    # Control flow and pattern matching: every case handled explicitly.
    "-Dclippy::wildcard_enum_match_arm",
    "-Dclippy::match_wildcard_for_single_variants",
    "-Dclippy::shadow_unrelated",
    "-Dclippy::shadow_same",
    "-Dclippy::let_underscore_must_use",
    "-Dclippy::let_underscore_untyped",
    # Resources and memory.
    "-Dclippy::mem_forget",
    "-Dclippy::rc_mutex",
    "-Dclippy::large_stack_arrays",
    # No debugging leftovers or hidden output.
    "-Dclippy::dbg_macro",
    "-Dclippy::print_stdout",
    "-Dclippy::print_stderr",
    "-Dclippy::use_debug",
    # Complexity, checked by clippy too (limits in clippy.toml); the
    # template's own limits are in project.rust.toml.
    "-Dclippy::cognitive_complexity",
    "-Dclippy::too_many_lines",
    "-Dclippy::fn_params_excessive_bools",
    # Sharing and copying: a shared handle is cloned visibly, nothing is copied for nothing.
    "-Dclippy::clone_on_ref_ptr",
    "-Dclippy::rc_buffer",
    "-Dclippy::redundant_clone",
    "-Dclippy::str_to_string",
    "-Dclippy::needless_collect",
    "-Dclippy::unnecessary_struct_initialization",
    "-Dclippy::collection_is_never_read",
    # Assertions say what they mean.
    "-Dclippy::missing_assert_message",
    # Evaluation: no hidden order, no work done only to be discarded.
    "-Dclippy::mixed_read_write_in_expression",
    "-Dclippy::or_fun_call",
    "-Dclippy::debug_assert_with_mut_call",
    "-Dclippy::set_contains_or_insert",
    "-Dclippy::path_buf_push_overwrite",
    "-Dclippy::verbose_file_reads",
    "-Dclippy::format_push_string",
    "-Dclippy::imprecise_flops",
    # One way to write a thing, so that a reader looks for no difference.
    "-Dclippy::branches_sharing_code",
    "-Dclippy::empty_enum_variants_with_brackets",
    "-Dclippy::empty_structs_with_brackets",
    "-Dclippy::equatable_if_let",
    "-Dclippy::if_then_some_else_none",
    "-Dclippy::iter_on_single_items",
    "-Dclippy::needless_raw_strings",
    "-Dclippy::nonstandard_macro_braces",
    "-Dclippy::renamed_function_params",
    "-Dclippy::rest_pat_in_fully_bound_structs",
    "-Dclippy::trait_duplication_in_bounds",
    "-Dclippy::try_err",
    "-Dclippy::type_repetition_in_bounds",
    "-Dclippy::unnecessary_self_imports",
    "-Dclippy::unneeded_field_pattern",
    "-Dclippy::use_self",
    "-Dclippy::useless_let_if_seq",
]
