# -*- coding: utf-8 -*-
{
    "name": "eLearning: Union Course Styling",
    "version": "19.0.1.0.0",
    "category": "Website/eLearning",
    "summary": "Shared look for the Union Steward Suite's courses",
    "description": """
eLearning: Union Course Styling
===============================

Assets only: the callouts, numbered steps, badges and screenshots used by
every ``union_elearning_*`` course, so the styling lives in one place. It
does nothing on its own; the courses depend on it.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/union-steward-addons",
    "depends": ["website_slides"],
    "data": [],
    "assets": {
        "web.assets_frontend": [
            "union_elearning_theme/static/src/scss/course_content.scss",
        ],
    },
    "application": False,
}
