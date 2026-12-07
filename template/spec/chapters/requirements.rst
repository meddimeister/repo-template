Requirements
============

.. note::
   Requirements use the keywords *shall* (mandatory), *should* (recommended)
   and *may* (optional). Each has a stable ID
   ``REQ-<AREA>-<NAME>``: the area and a few uppercase words saying what it
   requires (e.g. ``REQ-CI-ONE-TARGET``), never reused. Each has a statement,
   a rationale, a verification method (Test, Inspection, Analysis,
   Demonstration) and the use cases it satisfies. Reference one with
   ``:need:`REQ-GEN-EXAMPLE```.

General
-------

.. req:: Example requirement
   :id: REQ-GEN-EXAMPLE
   :satisfies: UC-EXAMPLE
   :rationale: ...
   :verification: Test

   The system shall ...

Overview
--------

.. needtable::
   :types: req
   :columns: id, title, satisfies, verification
   :style: table
