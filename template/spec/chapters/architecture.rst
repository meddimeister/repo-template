Architecture
============

System context
--------------

Diagrams live in ``spec/diagrams`` as ``.puml`` files and are rendered at
build time.

.. uml:: ../diagrams/system_context.puml
   :caption: System context
   :align: center

Components
----------

Small diagrams can also be written inline:

.. uml::
   :caption: Components

   @startuml
   skinparam componentStyle rectangle
   package "system" {
     [Component A] --> [Component B]
   }
   @enduml

.. todo:: Replace the example diagrams.
