# Import `render_template` from Flask to inject Python data into HTML.
from flask import render_template


SUPPORTED_LANGUAGES = {
    "en",
    "sl",
}

HALOVLEKA_CASE_STUDY_URLS = {
    "en": "https://www.martinmalic.com/portfolio/halovleka",
    "sl": "https://www.martinmalic.com/portfelj/halovleka",
}


def render_email(lead, sequence, step, unsubscribe_url):
    if not unsubscribe_url:
        raise ValueError("Cannot render an email without an unsubscribe URL.")
    
    language = lead["language"]

    if not language:
        raise ValueError("Lead has no language.")

    language = language.strip().lower()

    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported lead language: '{language}'.")
    halovleka_case_study = HALOVLEKA_CASE_STUDY_URLS[language]
    campaign = sequence["campaign_name"]
    sequence_version = sequence["version"]
    base_template_version = sequence["base_template_version"]
    step_number = step["step_number"]

    if not campaign:
        raise ValueError("Campaign sequence has no campaign name.")

    if base_template_version is None:
        raise ValueError(
            f"Sequence {sequence['id']} has no base template version."
        )

    primary_contact = lead["primary_contact"]

    if not primary_contact:
        raise ValueError(f"Lead {lead['id']} has no primary contact.")

    first_name = primary_contact.strip().split()[0]

    company_name = lead["display_name"]

    if not company_name:
        company_name = lead["registered_name"]

    if not company_name:
        raise ValueError(f"Lead {lead['id']} has no company name.")

    context = {
        "lead": lead,
        "sequence": sequence,
        "step": step,
        "first_name": first_name,
        "area": lead["area"],
        "company_name": company_name,
        "service": lead["service"],
        "halovleka_case_study": halovleka_case_study,
        "unsubscribe_url": unsubscribe_url,
    }


    html_content_template = (
        f"email/{campaign}/"
        f"v{sequence_version}/"
        f"{language}/"
        f"step_{step_number:02d}.html"
    )

    text_content_template = (
        f"email/{campaign}/"
        f"v{sequence_version}/"
        f"{language}/"
        f"step_{step_number:02d}.txt"
    )

    html_base_template = (
        f"email/base/"
        f"v{base_template_version}/"
        f"{language}/"
        f"base.html"
    )

    text_base_template = (
        f"email/base/"
        f"v{base_template_version}/"
        f"{language}/"
        f"base.txt"
    )

    html_content = render_template(
        html_content_template,
        **context,
    )

    html_body = render_template(
        html_base_template,
        content=html_content,
        **context,
    )

    text_content = render_template(
        text_content_template,
        **context,
    )
    text_body = render_template(
        text_base_template,
        content=text_content,
        **context,
    )

    if not html_body.strip():
        raise ValueError("Rendered HTML email body is empty.")

    if not text_body.strip():
        raise ValueError("Rendered plain-text email body is empty.")

    return {
        "html_body": html_body,
        "text_body": text_body,
    }