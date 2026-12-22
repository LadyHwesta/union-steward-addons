"""Builds every union course's data file from the lessons in courses/.

Run from the repository root after changing a lesson:

    python3 union_elearning_theme/tools/build_course_data.py

It writes <module>/data/slide_channel_data.xml for each course. Keep lessons
in step with the screens: when a menu, field or button is renamed, change it
here, rebuild, and retake the pictures with shoot.py.
"""
import importlib
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COURSES = ("steward", "grievance", "organizing", "hardship_fund", "setup")


# ---- lesson building blocks (styled by course_content.scss) ----

def p(text):
    return f"<p>{text}</p>"


def ul(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def steps(*items):
    return '<ol class="oe-steps">' + "".join(f"<li><p>{i}</p></li>" for i in items) + "</ol>"


def path(*names):
    return '<span class="oe-path">' + " › ".join(escape(n) for n in names) + "</span>"


def link(url, text):
    return f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(text)}</a>'


def callout(icon, label, text, kind=""):
    cls = f"oe-callout oe-callout-{kind}" if kind else "oe-callout"
    return (f'<div class="{cls}"><span class="oe-callout-icon"><i class="fa {icon}" /></span>'
            f'<div><span class="oe-callout-label">{escape(label)}</span><p>{text}</p></div></div>')


def note(label, text):
    return callout("fa-info-circle", label, text)


def tip(label, text):
    return callout("fa-lightbulb-o", label, text, "good")


def warn(label, text):
    return callout("fa-exclamation-triangle", label, text, "warn")


def shot(module, image, alt, caption):
    return (f'<div class="oe-diagram"><img src="/{module}/static/img/{image}" alt="{escape(alt)}" class="img-fluid" />'
            f'<p class="oe-diagram-caption"><span class="oe-diagram-caption-tag">Screenshot</span>{caption}</p></div>')


def flow(*stages):
    parts = []
    for i, (icon, text) in enumerate(stages):
        if i:
            parts.append('<span class="oe-flow-arrow"><i class="fa fa-long-arrow-right" /></span>')
        parts.append(f'<div class="oe-flow-step"><span class="oe-flow-step-icon"><i class="fa {icon}" /></span>'
                     f"{escape(text)}</div>")
    return '<div class="oe-diagram"><div class="oe-flow">' + "".join(parts) + "</div></div>"


def table(head, *rows):
    return ('<table class="table table-sm"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head)
            + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
            + "</tbody></table>")


# ---- the data file ----

def course_xml(course):
    m, xmlid = course["module"], course["xmlid"]
    cover = f"{m}/static/img/cover_{xmlid.removeprefix('channel_')}.png"
    enroll = "".join(f"ref('{g}'), " for g in course.get("groups", ()))
    out = [f'''    <record id="{xmlid}" model="slide.channel">
        <field name="name">{escape(course["name"])}</field>
        <field name="image_1920" type="base64" file="{cover}" />
        <field name="channel_type">training</field>
        <field name="description" type="html"><p>{escape(course["description"])}</p></field>
        <field name="visibility">members</field>
        <field name="enroll">invite</field>
        <field name="is_published" eval="True" />
        <field name="enroll_group_ids" eval="[(6, 0, [{enroll}])]" />
    </record>
''']
    seq = 0
    for s, (section, lessons) in enumerate(course["sections"], 1):
        seq += 10
        out.append(f'''    <record id="{xmlid}_s{s}" model="slide.slide">
        <field name="channel_id" ref="{xmlid}" />
        <field name="is_published" eval="True" />
        <field name="name">{escape(section)}</field>
        <field name="is_category" eval="True" />
        <field name="sequence">{seq}</field>
    </record>
''')
        for n, (lesson, parts) in enumerate(lessons, 1):
            seq += 1
            out.append(f'''    <record id="{xmlid}_s{s}_l{n}" model="slide.slide">
        <field name="channel_id" ref="{xmlid}" />
        <field name="is_published" eval="True" />
        <field name="name">{escape(lesson)}</field>
        <field name="slide_category">article</field>
        <field name="sequence">{seq}</field>
        <field name="html_content" type="html"><div class="oe-course-content">{"".join(parts)}</div></field>
    </record>
''')
    out.append(f'''    <record id="{xmlid}_quiz" model="slide.slide">
        <field name="channel_id" ref="{xmlid}" />
        <field name="is_published" eval="True" />
        <field name="name">Check what you've learned</field>
        <field name="slide_category">quiz</field>
        <field name="sequence">{seq + 50}</field>
    </record>
''')
    for q, (question, answers, right) in enumerate(course["quiz"], 1):
        out.append(f'''    <record id="{xmlid}_q{q}" model="slide.question">
        <field name="slide_id" ref="{xmlid}_quiz" />
        <field name="sequence">{q}</field>
        <field name="question">{escape(question)}</field>
    </record>
''')
        for a, answer in enumerate(answers, 1):
            out.append(f'''    <record id="{xmlid}_q{q}_a{a}" model="slide.answer">
        <field name="question_id" ref="{xmlid}_q{q}" />
        <field name="sequence">{a}</field>
        <field name="text_value">{escape(answer)}</field>
        <field name="is_correct" eval="{a - 1 == right}" />
    </record>
''')
    return "".join(out)


def write(course, root):
    target = Path(root) / course["module"] / "data" / "slide_channel_data.xml"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('<?xml version="1.0" encoding="utf-8" ?>\n<!-- Built by build_course_data.py: '
                      'edit the lessons and rebuild. -->\n<odoo noupdate="0">\n\n' + course_xml(course) + "</odoo>\n")
    print(target.relative_to(root), sum(len(ls) for _s, ls in course["sections"]), "lessons")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    for name in COURSES:
        write(importlib.import_module(f"courses.{name}").COURSE, ROOT)
