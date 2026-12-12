# To-dos store the name of what they are about: rename the ones made before
# union.hardship_request had a readable name ("union.hardship_request,12").
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["mail.activity"].search([("res_model", "=", "union.hardship_request")])._compute_res_name()
