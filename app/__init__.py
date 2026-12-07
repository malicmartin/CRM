"""
Application Factory Module
==========================

This module is responsible for creating and configuring the Flask
application instance.

Responsibilities
---------------
1. Load environment variables from .env files.
2. Create the Flask application object.
3. Validate required configuration values.
4. Register application blueprints.
5. Register global context processors.
6. Return a fully configured Flask application.

Why use an application factory?
------------------------------
Instead of creating the Flask app when the module is imported,
the application factory pattern creates it only when needed.

Benefits:
- Easier testing
- Better configuration management
- Supports multiple application instances
- Avoids import-time side effects
"""

# Standard library imports
import os
from pathlib import Path

# Third-party imports
from flask import Flask
from dotenv import load_dotenv

# Internal application imports
from .config.settings import get_settings


# ---------------------------------------------------------------------------
# Load environment variables
# ---------------------------------------------------------------------------

# Load environment variables from the default location (if one exists).
# This allows environment variables to be available immediately when
# the application starts.
load_dotenv()

# Determine the absolute path to the application's config directory.
# Path(__file__).resolve() gives the absolute path of this file.
# .parent returns the directory containing this file.
CONFIG_DIR = Path(__file__).resolve().parent / "config"

# Explicitly load the .env file from the config directory.
#
# This ensures configuration values are available even when
# the application is run from different working directories.
load_dotenv(CONFIG_DIR / ".env")


def create_app():
    """
    Create and configure the Flask application.

    This function is the application's factory function.
    It builds the Flask app, applies configuration,
    registers blueprints, and sets up globally available
    template variables.

    Returns
    -------
    Flask
        A fully configured Flask application instance.

    Raises
    ------
    RuntimeError
        If SECRET_KEY is missing from the environment.
    """

    # -----------------------------------------------------------------------
    # Create the Flask application instance
    # -----------------------------------------------------------------------
    #
    # __name__ helps Flask determine:
    # - where templates are located
    # - where static files are located
    # - the application's root path
    #
    app = Flask(__name__)

    # -----------------------------------------------------------------------
    # Load required security configuration
    # -----------------------------------------------------------------------

    # Retrieve SECRET_KEY from environment variables.
    #
    # Flask uses this key for:
    # - Session cookies
    # - CSRF protection extensions
    # - Signing secure data
    #
    secret_key = os.getenv("SECRET_KEY")

    # Fail fast if the secret key is missing.
    #
    # Running without a secret key would create a security risk,
    # so the application stops immediately with a clear error.
    if not secret_key:
        raise RuntimeError(
            "SECRET_KEY is not set. "
            "Add SECRET_KEY to your .env file."
        )

    # Store the secret key inside Flask's configuration dictionary.
    #
    # Flask and many extensions automatically look here
    # for security-related settings.
    app.config["SECRET_KEY"] = secret_key

    # -----------------------------------------------------------------------
    # Import blueprints
    # -----------------------------------------------------------------------
    #
    # These imports are intentionally placed inside the factory function.
    #
    # Benefits:
    # - Prevent circular imports
    # - Delay loading until app creation
    # - Improve startup flexibility
    #
    from app.main import main as main_blueprint
    from app.main.outbound import outbound as outbound_blueprint
    from app.main.today import today_bp  
    from app.main.remarketing import remarketing_bp
    from app.main.manual_tasks import manual_tasks_bp
    from app.main.outreach_stop import outreach_stop_bp

    # -----------------------------------------------------------------------
    # Register blueprints
    # -----------------------------------------------------------------------
    #
    # Blueprints allow the application to be split into
    # logical modules instead of placing all routes in one file.
    #
    # Example:
    #   main blueprint:
    #       Handles core pages.
    #
    #   outbound blueprint:
    #       Handles outbound communication features.
    #
    app.register_blueprint(main_blueprint)
    app.register_blueprint(outbound_blueprint)
    app.register_blueprint(today_bp) 
    app.register_blueprint(remarketing_bp) 
    app.register_blueprint(manual_tasks_bp)
    app.register_blueprint(outreach_stop_bp)
    # -----------------------------------------------------------------------
    # Global template context
    # -----------------------------------------------------------------------
    #
    # Context processors run automatically whenever Flask
    # renders a Jinja template.
    #
    # The returned dictionary is merged into the template
    # context and becomes available everywhere.
    #
    @app.context_processor
    def inject_settings():
        """
        Inject CRM settings into every Jinja template.

        Why use a context processor?
        ----------------------------
        Without this function, every route would need to do:

            return render_template(
                "page.html",
                crm_settings=get_settings()
            )

        By registering a context processor, Flask automatically
        provides crm_settings to every template.

        Example usage in a template:
            {{ crm_settings.daily_new_contact_max_emails }}

        Notes
        -----
        get_settings() is called every time a template is rendered,
        ensuring the latest values are available if the underlying
        settings source changes.
        """

        return {
            # Key available inside templates.
            #
            # Example:
            #   {{ crm_settings.some_value }}
            #
            "crm_settings": get_settings()
        }

    # -----------------------------------------------------------------------
    # Return configured application
    # -----------------------------------------------------------------------
    #
    # At this point:
    # - Environment variables have been loaded.
    # - The SECRET_KEY has been validated.
    # - Blueprints have been registered.
    # - Global template settings are available.
    #
    # The application is ready to run.
    #
    return app