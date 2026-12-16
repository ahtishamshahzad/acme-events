"""Business logic and database operations.

Endpoints in ``main.py`` stay thin: they call one function here and return its result.
Rules such as "no duplicate registrations" live in this module, and problems are
reported by raising domain exceptions (not HTTP errors), which ``main.py`` maps to
status codes. That keeps this layer independent of the web framework and easy to test.
"""
