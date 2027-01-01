Design
======

The design of the solution. Structure this chapter as the idea needs it, for
example by components, data or flows.

Diagrams live in ``spec/diagrams`` as ``.puml`` files and are rendered at
build time.

.. uml:: ../diagrams/system_context.puml
   :caption: System context
   :align: center

Small diagrams can also be written inline:

.. uml::
   :caption: Components

   @startuml
   skinparam componentStyle rectangle
   package "system" {
     [Component A] --> [Component B]
   }
   @enduml

.. todo:: Describe the design and replace the example diagrams.
