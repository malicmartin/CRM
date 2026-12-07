from flask import flash, redirect, render_template, request, url_for

from .main import main
from ..database_manager.db_connection import get_db_connection
from ..helpers.check_duplicate_lead import find_duplicate_lead
from ..helpers.create_lead import create_lead
from ..helpers.determine_campaign import determine_campaign
from ..helpers.enroll_lead_to_campaign import enroll_lead_to_campaign

# This Flask route decorator tells Flask,
# when someone visits /add-lead, execute
# add_lead() function. Permitted HTTP methods are
# GET and POST
@main.route("/add-lead", methods=["GET", "POST"])

def add_lead():
    # if the form is being processed (POST method)
    # which isn't the default, the default is GET
    # (the process gets displayed at first)
    if request.method == "POST":
        # a connection to the database is established
        conn = get_db_connection()
        cursor = conn.cursor()

        # we try to
        try: # check for duplicate leads
            # because, we are passing the database
            # cursor to our function, we maintain
            # the existing connection established prior
            duplicate = find_duplicate_lead(
                cursor,
                request.form.get("website")
                # we are extracting "website" key
                # from the form (Python dictionary)
            )
            # if a duplicate exists
            if duplicate:
                # we flash this message
                flash(
                    (   # we inform the user, which
                        # lead caused the conflict
                        # duplicate[0] -> Existing lead ID
                        # duplicate[1] -> Registered company name
                        # duplicate[2] -> Display company name
                        #
                        # Use registered_name if available;
                        # otherwise, fall back to display_name.
                        "Duplicate lead detected. "
                        f"This website already exists as "
                        f"'{duplicate[1] or duplicate[2]}' "
                        f"(lead #{duplicate[0]})."
                    ),
                    "warning"
                )
                # Return to the lead creation form.
                # The return prevents the remaining operations
                # from executing.
                return redirect(url_for("main.add_lead"))

            # No duplicate was found.
            # Insert the submitted lead information into the database.
            #
            # Returns the ID of the newly created lead. (integer)
            lead_id = create_lead(
                cursor,
                request.form
            )

            # CampaignAssignment object is stored in assignment variable
            # its individual attributes can be accessed using dot notation
            # assignment.campaign_id
            # assignment.campaign_name
            # assignment.sequence_version
            # assignment.state
            assignment = determine_campaign(
                cursor,
                lead_id
            )

            # now we pass the entire CampaignAssignment object
            # into enroll_lead_to_campaign function
            enroll_lead_to_campaign(
                cursor,
                lead_id,
                assignment
            )

            # Commit the database transaction - save the changes
            conn.commit()

            # If assignment state is "active" - flash an alert
            # informing the user the lead was enrolled
            if assignment.state == "active":
                flash(
                    "Lead created and enrolled in a campaign.",
                    "success"
                )
            # If assignment state is "amend", inform the user
            # the lead requires a manual review
            elif assignment.state == "amend":
                flash(
                    (
                        "Lead created, but campaign assignment "
                        "requires manual review."
                    ),
                    "warning"
                )
        # If there is an exception anywhere in the try block,
        # roll back uncommitted database operations and raise
        # an error
        except Exception:
            conn.rollback()
            raise
        # close the connection regardless of outcomes
        # within the entire try block
        finally:
            conn.close()
        # Redirect the user to the leads page after the lead
        # has been successfully created and processed.
        # url_for() generates the URL for the "main.leads"
        # endpoint, while redirect() sends the browser there.
        # (there is no redirect if there is an exception)
        return redirect(url_for("main.leads"))

    # If the request is a GET request, display the lead
    # creation form by rendering the add-lead.html template.
    return render_template("add-lead.html")