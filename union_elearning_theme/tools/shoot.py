"""Takes the union courses' screenshots from the made-up local.

1. Build the sample (see sample_union.py) and run Odoo on that database.
2. Run with a Python that has Playwright and its Chromium:

       python3 union_elearning_theme/tools/shoot.py http://localhost:8077 [name ...]

Give names (my_day, member, ...) to retake only those pictures.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = next((a for a in sys.argv[1:] if a.startswith("http")), "http://localhost:8077")
ONLY = [a for a in sys.argv[1:] if not a.startswith("http")]
A = "/odoo/action-"


def login(browser, name):
    page = browser.new_page(viewport={"width": 1280, "height": 800}, timezone_id="America/Los_Angeles")
    page.goto(f"{BASE}/web/login")
    page.fill("#login", name)
    page.fill("#password", name)
    page.click("form.oe_login_form button[type=submit]")
    page.wait_for_url("**/odoo**")
    return page


def record(page, model, *domain):
    ids = page.evaluate("""([model, domain]) => fetch('/web/dataset/call_kw', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jsonrpc: '2.0', params: {
        model, method: 'search', args: [domain], kwargs: {limit: 1}}})}).then(r => r.json()).then(r => r.result)""",
                        [model, [list(d) for d in domain]])
    if not ids:
        raise LookupError(f"no {model} matches {domain}")
    return ids[0]


def main():
    failed = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        dana, admin = login(browser, "dana"), login(browser, "admin")

        def shot(name, course, page, url, tab=None, click=None, clip=None, height=800, wait=".o_form_view, .o_list_view",
                 dialog=False):
            if ONLY and name not in ONLY:
                return
            try:
                page.set_viewport_size({"width": 1280, "height": height})
                page.goto(BASE + url)
                page.wait_for_selector(wait, timeout=15000)
                if tab:
                    page.click(f".o_notebook .nav-link:has-text('{tab}')")
                if click:
                    page.click(click)
                    page.mouse.move(2, 400)  # off the button, so no tooltip shows
                page.wait_for_timeout(1200)
                if page.query_selector(".o_error_dialog" if dialog else ".o_error_dialog, .modal-content:visible"):
                    raise RuntimeError(page.inner_text(".modal-content:visible")[:200])
                target = ROOT / f"union_elearning_{course}" / "static" / "img" / f"{name}.png"
                target.parent.mkdir(parents=True, exist_ok=True)
                box = page.query_selector(clip).bounding_box() if clip else None
                if box:  # a little air around the edges
                    box = {"x": max(box["x"] - 16, 0), "y": box["y"], "width": box["width"] + 32, "height": box["height"]}
                page.screenshot(path=str(target), **({"clip": box} if box else {}))
                print("wrote", target.relative_to(ROOT))
            except Exception as error:  # keep going: one bad picture shouldn't cost the rest
                failed.append(name)
                print("FAILED", name, str(error).split("\n")[0][:200])

        def rec(model, *domain):
            return record(dana, model, *domain)

        partner = "contacts.action_contacts/"
        marcus = rec("res.partner", ("name", "=", "Marcus Lee"))
        meeting = f"{A}union_weingarten.union_weingarten_meeting_action/"
        grievance = f"{A}union_grievance.union_grievance_action"
        g_marcus = rec("union.grievance", ("partner_id.name", "=", "Marcus Lee"))
        g_rosa = rec("union.grievance", ("partner_id.name", "=", "Rosa Delgado"))
        petition = rec("union.direct_action", ("action_type", "=", "petition"))
        hardship = f"{A}union_hardship_fund.union_hardship_request_action/"

        shot("my_day", "steward", dana, f"{A}my_day.action_my_day", wait=".o_my_day, .o_action_manager .card", height=1880)
        shot("member", "steward", dana, f"{A}{partner}{marcus}", tab="Membership", height=1500,
             clip=".o_notebook")
        shot("hierarchy", "steward", dana, f"{A}union_base.employer_contact_action",
             click=".o_cp_switch_buttons .o_hierarchy, .o_switch_view.o_hierarchy", height=560)
        shot("meeting_late", "steward", dana,
             f"{meeting}{rec('union.weingarten_meeting', ('release_requested_late', '=', True))}", height=560)
        shot("meeting_done", "steward", dana,
             f"{meeting}{rec('union.weingarten_meeting', ('state', '=', 'completed'))}", height=640)
        shot("grievance", "grievance", dana, f"{grievance}/{g_marcus}", height=760)
        shot("next_step", "grievance", dana, f"{grievance}/{g_rosa}", height=420)
        shot("list", "grievance", dana, grievance, height=340)
        shot("action", "organizing", dana, f"{A}union_direct_action.union_direct_action_action/{petition}", height=600)
        shot("outreach_tab", "organizing", dana, f"{A}union_direct_action.union_direct_action_action/{petition}",
             tab="Outreach", height=860)
        shot("outreach_board", "organizing", dana, f"{A}union_direct_action.union_outreach_action",
             click=".o_switch_view.o_kanban", height=460)
        review = rec("union.hardship_request", ("state", "=", "under_review"))
        shot("request", "hardship_fund", dana, f"{hardship}{review}", height=720)
        shot("case", "hardship_fund", dana, f"{hardship}{review}", height=900, clip=".o_notebook")
        shot("vote", "hardship_fund", dana, f"{hardship}{review}", height=640,
             click="button[name=action_open_vote]:has-text('Approve')", dialog=True)
        shot("paid", "hardship_fund", admin,
             f"{hardship}{rec('union.hardship_request', ('state', '=', 'paid'))}", tab="Payment", height=640)
        shot("committee", "hardship_fund", dana, f"{A}union_hardship_fund.union_hardship_committee_member_action",
             height=340)
        shot("settings", "hardship_fund", admin,
             f"{A}union_hardship_fund.union_hardship_fund_action/{record(admin, 'union.hardship_fund')}", height=760)
        if record(admin, "ir.module.module", ("name", "=", "union_hardship_contributions"), ("state", "=", "installed")):
            visitor = browser.new_page()  # not signed in, as a contributor sees it
            shot("contribute", "hardship_fund", visitor, "/hardship-fund/contribute", wait="form[action*=contribute]",
                 clip="#wrap section .col-lg-7", height=1000)
            shot("contributions", "hardship_fund", admin,  # only fund managers see who gave
                 f"{A}union_hardship_contributions.contribution_action", clip=".o_action_manager", height=360)
        shot("contract", "setup", dana,
             f"{A}union_base.union_contract_action/{rec('union.contract')}", height=520)
        shot("procedure", "setup", dana, f"{A}union_grievance.union_grievance_track_action/"
             f"{rec('union.grievance.track', ('name', '=', 'Contract interpretation'))}", height=560)
        shot("dues", "setup", dana, f"{A}{partner}{rec('res.partner', ('name', '=', 'Rosa Delgado'))}",
             tab="Membership", height=1500, clip=".o_notebook")
        shot("stewards", "setup", dana, f"{A}union_base.steward_roster_action", height=300)
        if not ONLY or "mailing" in ONLY:
            draft = record(admin, "mailing.mailing", ("subject", "=", "Unit meeting on Thursday"))
            shot("mailing", "organizing", dana, f"{A}mass_mailing.mailing_mailing_action_mail/{draft}", height=430)
        browser.close()
    if failed:
        sys.exit("Not taken: " + ", ".join(failed))


if __name__ == "__main__":
    main()
