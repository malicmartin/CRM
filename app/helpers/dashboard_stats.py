def get_table_count(cursor, table_name):
    # allowed_tables is a set containing two strings
    allowed_tables = {"leads", "outreach"}
    # the function checks, whether the table_name
    # is in allowed_tables, to protect against
    # a possible SQL injection
    if table_name not in allowed_tables:
        # if it is not, a ValueError is raised
        raise ValueError(f"Invalid table name: {table_name}")
    # if the table_name is in allowed_tables
    # the SQL query is executed, it asks how many rows
    # containing non-Null values exist in the table
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    # now we fetch the results and assign them to
    # the variable "result" (it is returned as a tuple)
    result = cursor.fetchone()
    # we return the first column of the tuple (result)
    return result[0]