"""
Importers: one per external source type (ADR-007 §1).

Each turns a source into project-native data (layer records), with an
import report, and never silently overwrites values from another source.
"""
