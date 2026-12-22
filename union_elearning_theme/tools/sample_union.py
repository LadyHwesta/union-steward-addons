"""A made-up union local for the course screenshots. Everyone here is invented.

Run it once, in odoo-bin shell, on a fresh database with the union suite,
My Day and the courses installed (never on a real union's database):

    odoo-bin shell -c union-test.conf -d union_courses --no-http \
        < union_elearning_theme/tools/sample_union.py

Then take the pictures with shoot.py. Logins: dana / dana (a steward),
admin / admin.
"""
from datetime import datetime, time, timedelta

if env['union.facility'].search_count([]):
    raise SystemExit("This database already has facilities: use a fresh one.")

today = fields.Date.context_today(env.user) if 'fields' in globals() else datetime.now().date()


def at(days, hour, minute=0):
    # Pacific time (UTC-8) kept simple: this is only for pictures.
    return datetime.combine(today + timedelta(days=days), time(hour, minute)) + timedelta(hours=8)


P = env['res.partner']
env.company.name = "Healthcare Workers Local 100"
steward_group = env.ref('union_base.group_union_steward')

# ---- the employer and its people ----
employer = P.create({'name': "Cedar Valley Health", 'is_company': True, 'city': "Cedar Valley"})
chief = P.create({'name': "Elaine Marsh", 'function': "Chief HR Officer", 'employer_role': 'hr',
                  'email': "e.marsh@cedarvalley.example"})
hr = P.create({'name': "Karen Holt", 'function': "HR Manager", 'employer_role': 'hr',
               'employer_reports_to_id': chief.id, 'email': "k.holt@cedarvalley.example"})
director = P.create({'name': "Tom Reyes", 'function': "Director of Nursing", 'employer_role': 'management',
                     'employer_reports_to_id': chief.id, 'email': "t.reyes@cedarvalley.example"})
manager = P.create({'name': "Beth Lawson", 'function': "Unit Manager, 3 West", 'employer_role': 'management',
                    'employer_reports_to_id': director.id, 'email': "b.lawson@cedarvalley.example"})

# ---- contract, facility, units, procedures ----
contract = env['union.contract'].create({
    'name': "Valley Memorial Hospital 2025-2028", 'employer_id': employer.id,
    'date_start': '2025-07-01', 'date_end': '2028-06-30', 'release_notice_hours': 48,
    'shift_notes': "Evening 1500-2330: 9% differential.\nNight 2300-0730: 18% differential."})
facility = env['union.facility'].create({
    'name': "Valley Memorial Hospital", 'code': "VMH", 'employer_id': employer.id,
    'street': "200 Orchard Road", 'city': "Cedar Valley", 'hr_rep_id': hr.id,
    'employer_contact_ids': [(6, 0, (hr | director | manager).ids)]})
service = env['union.unit'].create({'name': "Service and Technical", 'code': "S&T",
                                    'facility_id': facility.id, 'contract_id': contract.id})
prof = env['union.unit'].create({'name': "Professionals", 'code': "PROF",
                                 'facility_id': facility.id, 'contract_id': contract.id})
Track = env['union.grievance.track']
interpretation = Track.create({
    'name': "Contract interpretation", 'sequence': 10, 'contract_id': contract.id, 'article': "30.3",
    'notes': "If the union misses a deadline, the grievance is dismissed. If the employer misses its "
             "response, the grievance moves to the next step.",
    'step_ids': [(0, 0, dict(sequence=s, name=n, deadline_days=d, description=t)) for s, n, d, t in [
        (10, "Step 1 - HR Manager", 21, "Within 21 days of the incident."),
        (20, "Step 2 - Area Director", 14, "Within 14 days of the Step 1 response."),
        (30, "Arbitration", 30, "Within 30 days of the Step 2 response.")]]})
discipline = Track.create({
    'name': "Discipline and discharge", 'sequence': 20, 'contract_id': contract.id, 'article': "30.4",
    'step_ids': [(0, 0, dict(sequence=s, name=n, deadline_days=d, description=t)) for s, n, d, t in [
        (10, "Step 1 - HR Manager", 7, "Within 7 days of the discipline."),
        (20, "Step 2 - Area Director", 7, "Within 7 days of the Step 1 response."),
        (30, "Arbitration", 30, "Within 30 days of the Step 2 response.")]]})
Track.create({
    'name': "Employer grievance", 'sequence': 30, 'contract_id': contract.id, 'article': "30.5",
    'filed_by': 'employer',
    'step_ids': [(0, 0, dict(sequence=10, name="Area Director", description="See Article 30.5 for timing."))]})

# ---- members and stewards ----


def member(name, unit, job, shift, **extra):
    login = name.split()[0].lower()
    return P.create({'name': name, 'email': f"{login}@example.org", 'phone': "(555) 010-0%03d" % (100 + len(name) * 7),
                     'union_facility_id': facility.id, 'bargaining_unit_id': unit.id,
                     'job_classification': job, 'shift': shift, 'hire_date': '2019-04-08', **extra})


stewards = {}
for name, unit, job, shift in [("Dana Whitfield", service, "Certified Nursing Assistant", 'day'),
                               ("Luis Ortega", service, "Respiratory Therapist", 'night'),
                               ("Priya Nair", prof, "Social Worker", 'day')]:
    partner = member(name, unit, job, shift, is_steward=True, steward_unit_ids=[(6, 0, unit.ids)],
                     steward_designated_date='2026-02-02')
    login = name.split()[0].lower()
    groups = [env.ref('base.group_user').id, steward_group.id]
    if login == 'dana':
        groups += [env.ref('base.group_partner_manager').id, env.ref('mass_mailing.group_mass_mailing_user').id]
    env['res.users'].with_context(no_reset_password=True).create({
        'name': name, 'login': login, 'password': login, 'partner_id': partner.id, 'tz': 'America/Los_Angeles',
        'group_ids': [(6, 0, groups)]})
    stewards[login] = partner
dana, luis, priya = stewards['dana'], stewards['luis'], stewards['priya']
env.ref('base.user_admin').write({'name': "Robin Hale", 'tz': 'America/Los_Angeles',
                                  'group_ids': [(4, steward_group.id)]})

rosa = member("Rosa Delgado", service, "Phlebotomist", 'evening')
marcus = member("Marcus Lee", service, "Environmental Services Tech", 'night')
ines = member("Ines Carvalho", service, "Dietary Aide", 'day')
theo = member("Theo Brandt", service, "Pharmacy Technician", 'evening')
grace = member("Grace Okafor", prof, "Physical Therapist", 'day')
hugo = member("Hugo Lindqvist", prof, "Speech Language Pathologist", 'day')
(rosa | marcus | ines | dana | luis | grace).action_mark_dues_current()

# ---- Weingarten meetings ----
Meeting = env['union.weingarten_meeting']
Meeting.create({'partner_id': rosa.id, 'subject': "Late arrivals in November", 'steward_ids': [(6, 0, dana.ids)],
                'request_date': at(-1, 9), 'scheduled_date': at(3, 14), 'location': "HR conference room",
                'state': 'scheduled'})
late = Meeting.create({'partner_id': theo.id, 'subject': "Missing controlled-substance count",
                       'steward_ids': [(6, 0, luis.ids)], 'request_date': at(0, 8), 'scheduled_date': at(1, 10),
                       'location': "Pharmacy office", 'state': 'scheduled'})
Meeting.create({'partner_id': ines.id, 'subject': "Complaint from a visitor"})
done = Meeting.create({
    'partner_id': marcus.id, 'subject': "Unscheduled absence last month", 'steward_ids': [(6, 0, dana.ids)],
    'request_date': at(-15, 9), 'scheduled_date': at(-12, 13), 'location': "HR conference room", 'state': 'completed',
    'management_rep': "Sam Pruitt, night supervisor (took notes)",
    'notes': "Purpose given: unscheduled absence.\nAsked: who he called, when, and why no doctor's note.\n"
             "Marcus said he phoned the charge desk at 21:40 and spoke to the night supervisor.\n"
             "Shown: the call-in log for that night (copy requested).\n"
             "Next: management will answer by Friday."})

# ---- grievances ----
G = env['union.grievance']
main = G.create({'partner_id': marcus.id, 'steward_id': dana.id, 'track_id': discipline.id,
                 'incident_date': today - timedelta(days=4), 'date_filed': today - timedelta(days=4),
                 'response_deadline_date': today + timedelta(days=3), 'cba_article': "15.1",
                 'description': f"On or about {today - timedelta(days=4):%B %-d}, the grievant was issued a written warning for an unscheduled "
                                "absence he had reported to the night supervisor before his shift.\n\n"
                                "This violates the contract, including but not limited to Article 15, Section 1 "
                                "(just cause).\n\nRemedy: remove the warning from his file and make him whole."})
done.grievance_id = main.id
G.create({'partner_id': rosa.id, 'steward_id': dana.id, 'track_id': interpretation.id,
          'incident_date': today - timedelta(days=30), 'date_filed': today - timedelta(days=5),
          'step_id': interpretation.step_ids[1].id, 'response_deadline_date': today + timedelta(days=9),
          'cba_article': "12.5", 'description': "Evening differential not paid for three shifts."})
G.create({'partner_id': theo.id, 'steward_id': luis.id, 'track_id': interpretation.id,
          'incident_date': today - timedelta(days=24), 'date_filed': today - timedelta(days=24),
          'response_deadline_date': today - timedelta(days=3), 'cba_article': "9.2"})
G.create({'partner_id': grace.id, 'track_id': interpretation.id, 'incident_date': today - timedelta(days=2),
          'date_filed': today - timedelta(days=2), 'response_deadline_date': today + timedelta(days=19),
          'cba_article': "11.4"})
closed = G.create({'partner_id': ines.id, 'steward_id': dana.id, 'track_id': interpretation.id,
                   'incident_date': today - timedelta(days=60), 'date_filed': today - timedelta(days=40)})
closed.write({'state': 'closed', 'outcome': 'settled'})

# ---- direct actions and outreach ----
A = env['union.direct_action']
petition = A.create({
    'name': "Safe Staffing Petition", 'action_type': 'petition', 'date': at(9, 12), 'organizer_id': dana.id,
    'unit_ids': [(6, 0, (service | prof).ids)], 'participant_ids': [(6, 0, (luis | priya).ids)],
    'notes': "Ask: fill the six vacant night positions.\nTo: Tom Reyes, Director of Nursing.\n"
             "Goal: 70% of both units signed by the 30th.",
    'team_user_ids': [(6, 0, (dana | luis | priya).user_ids.ids)],
    'outreach_subject': "Will you sign for safe staffing?",
    'outreach_body': "<p>Hi {first_name},</p><p>We're asking the hospital to fill the six vacant night positions. "
                     "Can I count on your signature?</p><p>{my_name}</p>"})
for who, user, state in [(rosa, dana, 'on_board'), (marcus, dana, 'replied'), (ines, dana, 'to_contact'),
                         (theo, luis, 'contacted'), (grace, priya, 'on_board'), (hugo, priya, 'follow_up')]:
    env['union.outreach'].create({
        'action_id': petition.id, 'partner_id': who.id, 'user_id': user.user_ids.id, 'state': state,
        'last_contact_date': False if state == 'to_contact' else today - timedelta(days=2)})
A.create({'name': "Button Day", 'action_type': 'button_day', 'date': at(16, 7), 'unit_ids': [(6, 0, service.ids)]})
rally = A.create({'name': "Rally at the Main Entrance", 'action_type': 'rally', 'date': at(-20, 12),
                  'organizer_id': luis.id, 'state': 'completed'})

# ---- hardship fund ----
company = env.company
Account = env['account.account']
expense = Account.create(
    {'name': "Hardship Assistance", 'code': "630100", 'account_type': 'expense'})
bank = Account.search([('account_type', '=', 'asset_cash')], limit=1) or Account.create(
    {'name': "Union Checking", 'code': "101100", 'account_type': 'asset_cash'})
income = Account.search([('account_type', '=', 'income')], limit=1) or Account.create(
    {'name': "Dues and Contributions", 'code': "400100", 'account_type': 'income'})
hf = env.ref('union_hardship_fund.hardship_fund')
hf.write({'organization_type': 'separate', 'is_501c3': True, 'require_case_record': True, 'max_per_request': 1000,
          'max_per_year': 1500, 'disbursement_account_id': expense.id, 'payment_account_id': bank.id})
# The committee: two of our stewards, one from another hospital, and a treasurer.
eastside = env['union.facility'].create({'name': "Eastside Medical Center", 'code': "EMC",
                                         'employer_id': employer.id, 'city': "Cedar Valley"})
omar = P.create({'name': "Omar Haddad", 'email': "omar@example.org", 'union_facility_id': eastside.id})
robin = env.ref('base.user_admin').partner_id
Seat = env['union.hardship_committee_member']
for who, role in [(dana, 'chair'), (priya, 'reviewer'), (omar, 'reviewer'), (robin, 'treasurer')]:
    seat = Seat.create({'fund_id': hf.id, 'partner_id': who.id, 'role': role, 'date_start': '2026-01-01',
                        'date_end': '2027-12-31', 'agreement_date': '2025-12-15'})
    seat.with_context(no_reset_password=True).action_give_access()
seats = {s.partner_id: s.user_id for s in Seat.search([])}
journal = env['account.journal'].search([('type', '=', 'general'), ('company_id', '=', company.id)], limit=1) \
    or env['account.journal'].create({'name': "Miscellaneous", 'code': "MISC", 'type': 'general'})
fund = env.ref('union_hardship_fund.analytic_account_hardship_fund')
move = env['account.move'].create({
    'move_type': 'entry', 'journal_id': journal.id, 'ref': "Fall fundraiser for the Hardship Fund", 'line_ids': [
        (0, 0, {'account_id': bank.id, 'debit': 5000, 'credit': 0, 'name': "Fall fundraiser"}),
        (0, 0, {'account_id': income.id, 'debit': 0, 'credit': 5000, 'name': "Fall fundraiser",
                'analytic_distribution': {str(fund.id): 100.0}})]})
move.action_post()
R = env['union.hardship_request']
(ines | theo | hugo).write({'street': "14 Alder Street", 'city': "Cedar Valley"})


def vote(request, *people):
    for who in people:
        env['union.hardship_vote_wizard'].with_user(seats[who]).create({
            'request_id': request.id, 'decision': 'approve', 'no_conflict': True,
            'comment': "Meets the criteria, and the need is clear."}).action_vote()


R.with_user(luis.user_ids).create({'fund_id': hf.id, 'partner_id': hugo.id, 'amount_requested': 400,
                                   'reason': "Emergency travel for a funeral.", 'need_category': 'funeral'})
paid = R.with_user(seats[dana]).create({
    'fund_id': hf.id, 'partner_id': theo.id, 'amount_requested': 900, 'need_category': 'housing',
    'date_requested': today - timedelta(days=12), 'reason': "Rent after unpaid leave.",
    'verification': "Saw the lease and the past-due notice.", 'relationship': 'none',
    'selection_basis': "Risk of losing housing after unplanned loss of pay (criteria, part 2)."})
paid.action_review()
paid.amount_approved = 750
vote(paid, dana, omar)
paid.with_user(seats[robin]).payment_reference = "Check 1042"
paid.with_user(seats[robin]).action_mark_paid()
review = R.with_user(seats[dana]).create({
    'fund_id': hf.id, 'partner_id': ines.id, 'amount_requested': 600, 'need_category': 'transportation',
    'reason': "Car repair needed to get to work.", 'verification': "Saw the garage's written estimate.",
    'selection_basis': "Sudden cost that stops the member getting to work (criteria, part 4).",
    'relationship': 'none'})
review.action_review()
vote(review, priya)

# ---- a member email, not sent ----
env['mailing.mailing'].create({
    'subject': "Unit meeting on Thursday", 'mailing_type': 'mail', 'user_id': dana.user_ids.id,
    'mailing_model_id': env.ref('mass_mailing.model_mailing_list').id,
    'contact_list_ids': [(6, 0, service.mailing_list_id.ids)],
    'body_arch': "<p>Hi all,</p><p>Our next unit meeting is Thursday at 5:30 pm in the union hall. We'll go over the "
                 "staffing petition.</p><p>Dana</p>",
    'body_html': "<p>Hi all,</p><p>Our next unit meeting is Thursday at 5:30 pm in the union hall. We'll go over the "
                 "staffing petition.</p><p>Dana</p>"})

# ---- online contributions, when that app is installed: Odoo's Demo provider takes the "payments" ----
if 'union.hardship_contribution' in env:
    income = env['account.account'].create({
        'name': "Hardship Fund Contributions", 'code': "410900", 'account_type': 'income_other'})
    hf.write({'contribution_account_id': income.id, 'contributions_open': True,
              'timezone': 'America/Los_Angeles'})

env.cr.commit()
print("Sample local ready:", P.search_count([('union_facility_id', '!=', False)]), "members, fund balance",
      hf.balance)
