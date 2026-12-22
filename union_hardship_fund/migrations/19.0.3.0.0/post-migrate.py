# The accounts moved from the company's settings to the fund, and each request
# now belongs to a fund and has a case number. The old columns are still there
# until the upgrade finishes.
from odoo import SUPERUSER_ID, api
from odoo.tools.sql import column_exists


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    fund = env.ref("union_hardship_fund.hardship_fund")
    if column_exists(cr, "res_company", "union_hardship_disbursement_account_id"):
        cr.execute("""
            SELECT id, union_hardship_disbursement_account_id,
                   union_hardship_payable_account_id
              FROM res_company
             WHERE union_hardship_disbursement_account_id IS NOT NULL
                OR union_hardship_payable_account_id IS NOT NULL
          ORDER BY id LIMIT 1""")
        for company, disbursement, payment in cr.fetchall():
            fund.write({"company_id": company, "disbursement_account_id": disbursement,
                        "payment_account_id": payment})
    requests = env["union.hardship_request"].search([], order="id")
    for request in requests:
        request.write({
            "fund_id": request.fund_id.id or fund.id,
            "name": request.name or env["ir.sequence"].next_by_code("union.hardship_request")})
