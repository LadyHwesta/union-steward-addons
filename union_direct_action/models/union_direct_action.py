# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class UnionDirectAction(models.Model):
    _name = "union.direct_action"
    _description = "Union Direct Action"
    _inherit = ["mail.thread"]
    _order = "date desc"

    name = fields.Char(required=True)
    action_type = fields.Selection(
        [("informational_picket", "Informational Picket"),
         ("rally", "Rally"),
         ("petition", "Petition"),
         ("button_day", "Button Day"),
         ("know_your_rights", "Know-Your-Rights Training"),
         ("press", "Press Action"),
         ("outreach", "Outreach Drive"),
         ("other", "Other")],
        required=True, tracking=True)
    date = fields.Datetime(tracking=True)
    unit_ids = fields.Many2many("union.unit", string="Units")
    organizer_id = fields.Many2one(
        "res.partner", string="Organizer",
        domain=[("is_steward", "=", True)])
    participant_ids = fields.Many2many(
        "res.partner", "union_direct_action_participant_rel",
        "action_id", "partner_id", string="Participants")
    state = fields.Selection(
        [("planned", "Planned"),
         ("completed", "Completed"),
         ("cancelled", "Cancelled")],
        default="planned", tracking=True)
    notes = fields.Text()

    # Outreach: a list of people to reach, split between the team.
    team_user_ids = fields.Many2many(
        "res.users", "union_direct_action_team_rel", "action_id", "user_id",
        string="Outreach Team", domain=[("share", "=", False)],
        help="Who shares the outreach list. Split Between Team deals the "
             "unassigned contacts out among them.")
    outreach_ids = fields.One2many("union.outreach", "action_id", string="Outreach List")
    outreach_subject = fields.Char(string="Email Subject")
    outreach_body = fields.Html(
        string="Email Message", sanitize_style=True,
        help="Sent by Send Intro Email, or filled into the composer by the "
             "Email button. {first_name}, {name} and {my_name} are filled in "
             "for each contact.")
    outreach_attachment_ids = fields.Many2many(
        "ir.attachment", "union_direct_action_outreach_attachment_rel", "action_id",
        "attachment_id", string="Email Attachments",
        help="Attached to every email the message is sent in.")
    outreach_count = fields.Integer(compute="_compute_outreach_counts")
    outreach_on_board_count = fields.Integer(compute="_compute_outreach_counts")
    outreach_unassigned_count = fields.Integer(compute="_compute_outreach_counts")

    @api.depends("outreach_ids.state", "outreach_ids.user_id")
    def _compute_outreach_counts(self):
        for action in self:
            rows = action.outreach_ids
            action.outreach_count = len(rows)
            action.outreach_on_board_count = len(rows.filtered(lambda r: r.state == "on_board"))
            action.outreach_unassigned_count = len(rows.filtered(lambda r: not r.user_id))

    def action_split_outreach(self):
        """Deal the unassigned contacts out to the team, each to whoever has
        the fewest so far, so earlier assignments are kept and the load
        evens out. A contact who appears more than once can't (one row per
        contact), so nobody gets the same person twice."""
        for action in self:
            team = action.team_user_ids
            if not team:
                raise UserError(_("Add the outreach team first."))
            load = {user: len(action.outreach_ids.filtered(lambda r, u=user: r.user_id == u))
                    for user in team}
            for row in action.outreach_ids.filtered(lambda r: not r.user_id).sorted("partner_name"):
                user = min(team, key=lambda u: (load[u], u.name or "", u.id))
                row.user_id = user
                load[user] += 1
        return True

    def action_open_outreach(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "union_direct_action.union_outreach_action")
        action["domain"] = [("action_id", "=", self.id)]
        action["context"] = {
            "default_action_id": self.id,
            "search_default_group_user": 1,
        }
        action["name"] = _("Outreach: %s", self.name)
        return action

    def action_add_outreach_contacts(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Add to Outreach List"),
            "res_model": "union.outreach.add",
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "new",
            "context": {"default_action_id": self.id},
        }
