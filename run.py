"""
Application entry point.

This file is responsible for:

1. Creating the Flask application by calling the
   application factory function create_app().

2. Starting Flask's built-in development server when
   this file is executed directly.

Example:

    python run.py

This is typically the first file executed when
developing or testing the application locally.
"""

from app import create_app

"""
Create and configure the Flask application.

The create_app() function lives inside app/__init__.py
and is responsible for:

    - Creating the Flask instance
    - Registering blueprints
    - Registering template context processors
    - Applying any application configuration

The returned object becomes the application's
central controller.
"""
app = create_app()

"""
__name__ contains the name of the currently
executing module.

When this file is executed directly:

    python run.py

__name__ becomes "__main__"

When imported by another module:

    import run

__name__ becomes "run"

This condition prevents the development server
from starting accidentally when the file is
imported elsewhere.
"""
if __name__ == "__main__":

    """
    Start Flask's built-in development server.

    debug=True
        Enables auto-reload and detailed error pages.

    host="0.0.0.0"
        Allows connections from any network interface.
        Useful when accessing the CRM from another
        machine on the same network.

    port=8080
        Makes the application available on:

            http://localhost:8080

        instead of Flask's default port 5000.
    """
    app.run(
        debug=True,
        use_reloader=False,
        host="0.0.0.0",
        port=8080
    )