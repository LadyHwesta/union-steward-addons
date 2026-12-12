# To-dos store the name of what they are about: rename the ones made before
# union.weingarten_meeting had a readable name ("union.weingarten_meeting,12").
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["mail.activity"].search([("res_model", "=", "union.weingarten_meeting")])._compute_res_name()
