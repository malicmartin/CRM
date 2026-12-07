from flask import render_template, request, redirect, url_for
# import main Blueprint from the parent folder (main)
from .main import main

from ..helpers.contact_data import (
    get_contact,
    get_contact_outreach
)

from ..helpers.update_contact import update_contact

from ..helpers.communication_history_data import (
    get_communication_history,
    create_communication_history,
    update_communication_history,
    get_enrollment_summary
)
# Register a route with the Blueprint "main", /contacts is
# the URL path, <int:id> is a dynamic URL parameter that
# allows us to target a contact, the route accepts GET and
# POST HTTP methods
@main.route("/contacts/<int:id>", methods=["GET", "POST"])
# when a user visits the URL, this function gets triggered
# the id argument receives the contact ID from the URL
def contact(id):
    # if POST method is triggered
    if request.method == "POST":
        # we call the update_contact function in helpers/update_contact.py
        # and supply it with id and request.form as arguments
        update_contact(
            id,
            request.form
        )
        # Redirect back to the contact page after the update.
        # This prevents the browser from resubmitting the form on refresh.
        return redirect(
            url_for(
                "main.contact",
                id=id
            )
        )
    # Retrieve the contact record from the leads table.
    contact = get_contact(id)
    # if contact is None, inform the user via a 404 response
    if contact is None:
        return "Contact not found", 404
    # Retrieve the outreach record associated with the contact
    # from the outreach table.
    outreach = get_contact_outreach(id)
    # Render the contact page, passing the contact and outreach data
    # to the HTML template.
    return render_template(
        "contact.html",
        contact=contact,
        outreach=outreach
    )

# register a route with Blueprint "main", it allows
# two HTTP methods - GET and POST. When a user visits
# the route, communication_history gets called with id
# from the URL as an argument
@main.route(
    "/contacts/<int:id>/communication-history",
    methods=["GET", "POST"]
)
def communication_history(id):
    # store the information about a contact from
    # in the leads table into the contact variable
    contact = get_contact(id)
    # if the contact does not exist, flag this
    # as a 404 response
    if contact is None:
        return "Contact not found", 404
    # if the request.method is POST 
    # (the user has submitted the form)
    if request.method == "POST":
        # Retrieve the communication_id value submitted
        # through the HTML form. This identifies whether
        # the user is editing an existing communication record.
        communication_id = request.form.get(
            "communication_id"
        )
        # If communication_id exists, the user is editing
        # an existing communication-history record.
        if communication_id:
            # Call update_communication_history() from the
            # communication_history_data helper and pass:
            # - communication_id: identifies the record to update
            # - lead_id: identifies the contact who owns the record
            # - form_data: contains the submitted form information
            update_communication_history(
                # identifies which record to update
                communication_id=communication_id,
                # identifies which lead owns the record
                lead_id=contact["id"],
                # supplies the submitted form (updates)
                form_data=request.form
            )
        # otherwise (no communication_id)
        else:
            # the user is creating a record.
            create_communication_history(
                # identifies the owner of the new record
                lead_id=contact["id"],
                # supplies the information to record
                form_data=request.form
            )
        # Redirect the user back to the communication-history
        # page after creating or updating the record.
        # This prevents the browser from resubmitting the POST
        # request when the page is refreshed.
        return redirect(
            url_for(
                "main.communication_history",
                id=id
            )
        )

    # if the HTTP request is GET (rather than POST)
    # the function retrieves all the rows of records
    # we have for a contact through their id (or None) 
    # and stores it in variable: history
    history = get_communication_history(
        contact["id"]
    )
    # Render the communication-history HTML template and pass
    # the contact information, communication records and
    # campaign enrollment summary to the template.
    return render_template(
        "communication-history.html",
        contact=contact,
        history=history,
        enrollment_summary=get_enrollment_summary(contact["id"])
    )