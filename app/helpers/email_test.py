from app.mailer.sender import send_email


send_email(
    to="martinmalic.1992@gmail.com",
    subject="Test Email",
    template_name="base-email-text-only.html",
    context={
        "first_name": "Martin",
        "keyword": "web developer",
        "area": "Ljubljana",
        "company_name": "Example Company",

        "avatar_url": (
            "https://martinmalic.com/"
            "static/images/martin-malic-avatar.webp"
        ),

        "phone": "+38668683073",
        "website": "https://martinmalic.com",
    },
)

print("Email sent!")