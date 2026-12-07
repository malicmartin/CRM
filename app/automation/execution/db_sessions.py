# Import contextmanager from Python's contextlib module.
# contextmanager allows us to create a context manager
# using a regular generator function.
# This makes it possible to use the function with a
# "with" statement, just like opening a file or database
# connection using a context manager.
from contextlib import contextmanager
# Import the database connection helper.
# This function is responsible for establishing a connection
# to the CRM database.
from ...database_manager.db_connection import get_db_connection

# Use the contextmanager decorator to turn this generator
# function into a context manager.
# This allows callers to use transaction() with a "with"
# statement to manage the database connection lifecycle.
@contextmanager
def transaction():
    """
    conn launches the get_db_connection function
    Create and return a connection to the CRM database.
    Rows are returned as dictionary-like objects.
    """
    conn = get_db_connection()
    # Start a try block to handle any exceptions that occur
    # while the database operations are being performed.
    try:
        # yield temporarily hands control back to the code
        # inside the "with" statement.
        # It provides two objects to the caller:
        # 1. conn: the database connection.
        # 2. conn.cursor(): a cursor used to execute SQL queries.
        # After the caller finishes executing its code,
        # execution resumes here.
        yield conn, conn.cursor()
    # If an exception occurs inside the "with" block,
    # execution continues here.
    except Exception:
        # Roll back the current database transaction.
        # This reverses uncommitted database changes and
        # prevents partially completed operations from
        # being saved.
        conn.rollback()
        # Re-raise the original exception.
        # This allows the calling code to handle the error
        # instead of silently ignoring it.
        raise
    # The finally block always executes, regardless of
    # whether the operation succeeded or raised an exception.
    finally:
        # Close the database connection after the operation.
        # This releases the database resources associated
        # with the connection.
        conn.close()