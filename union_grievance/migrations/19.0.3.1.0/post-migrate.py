# Date Closed for grievances already closed: the day the chatter recorded the
# change to Closed, or failing that the day the grievance was last changed.
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    cr.execute("""
        UPDATE union_grievance g SET date_closed = COALESCE(
            (SELECT max(m.date)::date
               FROM mail_tracking_value v
               JOIN mail_message m ON m.id = v.mail_message_id
               JOIN ir_model_fields f ON f.id = v.field_id
              WHERE m.model = 'union.grievance' AND m.res_id = g.id
                AND f.model = 'union.grievance' AND f.name = 'state'
                AND v.new_value_char = 'Closed'),
            g.write_date::date)
         WHERE g.state = 'closed' AND g.date_closed IS NULL
    """)

    # To-dos store the name of what they are about: rename the ones made
    # before grievances had a readable name ("union.grievance,12").
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["mail.activity"].search([("res_model", "=", "union.grievance")])._compute_res_name()
