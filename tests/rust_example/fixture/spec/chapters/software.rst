Software
========

Requirements
------------

.. req:: Parse bounded numbers
   :id: REQ-DEMO-PARSE
   :satisfies: UC-EXAMPLE
   :rationale: The example needs one requirement to trace to.
   :verification: Test

   The demo program shall print a number given as its argument when it is
   at most 100, and fail otherwise.

Design
------

.. comp:: Demo parser
   :id: COMP-DEMO
   :satisfies: REQ-DEMO-PARSE

   Parses text into numbers within a limit; the program ``demo.program``
   applies a limit of 100.

.. unit:: Limit
   :id: UNIT-DEMO-LIMIT
   :belongs_to: COMP-DEMO

   An upper bound; zero means unbounded.

.. unit:: Parser
   :id: UNIT-DEMO-PARSER
   :belongs_to: COMP-DEMO

   Parses text into a number and checks it against a limit.

.. unit:: Normalize
   :id: UNIT-DEMO-NORMALIZE
   :belongs_to: COMP-DEMO

   Strips the whitespace around a number; it shares the parser's file.

Safety analysis
---------------

.. fm:: Value above the limit accepted
   :id: FM-DEMO-OVER-LIMIT
   :affects: COMP-DEMO

   A number above the limit passes as valid.

.. mit:: Bound check
   :id: MIT-DEMO-BOUND
   :mitigates: FM-DEMO-OVER-LIMIT

   Every parsed value is checked against the limit before it is returned.

.. fm:: Wrong bound decision
   :id: FM-DEMO-LIMIT-WRONG
   :affects: UNIT-DEMO-LIMIT
   :argument: One comparison; its unit tests cover both outcomes and the
      unbounded case.

   The limit allows a value it should reject, or the reverse.

.. fm:: Text misread as a number
   :id: FM-DEMO-MISREAD
   :affects: UNIT-DEMO-PARSER
   :argument: The standard library parses; the unit adds no decision of its
      own beyond the bound check.

   Text that is no number yields a number.

.. fm:: Digits stripped
   :id: FM-DEMO-STRIPPED
   :affects: UNIT-DEMO-NORMALIZE
   :argument: No decision of its own; the standard library trims.

   Normalizing removes part of the number.

Cybersecurity analysis
----------------------

.. ctrl:: Input validation
   :id: CTRL-DEMO-INPUT
   :mitigates: THR-DEMO-MALICIOUS-INPUT

   The argument is parsed strictly and bounded; anything else is rejected.

.. threat:: Malformed argument
   :id: THR-DEMO-MALICIOUS-INPUT
   :affects: COMP-DEMO
   :category: malicious-input

   An argument crafted to crash the program or overflow a number.

.. threat:: Spoofing
   :id: THR-DEMO-SPOOFING
   :affects: COMP-DEMO
   :category: spoofing
   :not_applicable: No identities or sessions.

.. threat:: Tampering
   :id: THR-DEMO-TAMPERING
   :affects: COMP-DEMO
   :category: tampering
   :not_applicable: No stored or transmitted data.

.. threat:: Repudiation
   :id: THR-DEMO-REPUDIATION
   :affects: COMP-DEMO
   :category: repudiation
   :not_applicable: No actions to attribute.

.. threat:: Information disclosure
   :id: THR-DEMO-DISCLOSURE
   :affects: COMP-DEMO
   :category: information-disclosure
   :not_applicable: Handles no confidential data.

.. threat:: Denial of service
   :id: THR-DEMO-DOS
   :affects: COMP-DEMO
   :category: denial-of-service
   :not_applicable: Runs once per call, in constant time.

.. threat:: Elevation of privilege
   :id: THR-DEMO-PRIVILEGE
   :affects: COMP-DEMO
   :category: elevation-of-privilege
   :not_applicable: Runs with the caller's rights and grants none.

.. threat:: Compromised dependency
   :id: THR-DEMO-SUPPLY-CHAIN
   :affects: COMP-DEMO
   :category: supply-chain
   :not_applicable: Uses the standard library only.
