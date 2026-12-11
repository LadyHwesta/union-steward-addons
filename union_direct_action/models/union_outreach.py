# -*- coding: utf-8 -*-
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import is_html_empty

OUTREACH_STATES = [
    ("to_contact", "To Contact"),
    ("contacted", "Contacted"),
    ("replied", "Replied"),
    ("follow_up", "Follow Up"),
    ("on_board", "On Board"),
    ("declined", "Declined"),
]
# Where a reply from the contact moves a row. Later stages stay put: a reply
# from someone already on board, or who declined, doesn't reopen anything.
REPLY_MOVES_FROM = ("to_contact", "contacted", "follow_up")


class UnionOutreach(models.Model):
    """One person to reach for a direct action, and which teammate reaches
    them. Splitting a list between the team, emailing from the row and
    replies coming back to it are the whole point."""

    _name = "union.outreach"
    _description = "Outreach Contact"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "action_id, state_sequence, partner_name"
    _rec_name = "partner_name"

    action_id = fields.Many2one(
        "union.direct_action", string="Direct Action", required=True,
        ondelete="cascade", index=True)
    partner_id = fields.Many2one(
        "res.partner", string="Contact", required=True, ondelete="cascade",
        index=True, tracking=True)
    partner_name = fields.Char(related="partner_id.name", store=True, string="Name")
    email = fields.Char(related="partner_id.email", readonly=False)
    phone = fields.Char(related="partner_id.phone", readonly=False)
    user_id = fields.Many2one(
        "res.users", string="Assigned To", index=True, tracking=True,
        domain=[("share", "=", False)])
    state = fields.Selection(
        OUTREACH_STATES, string="Status", default="to_contact", required=True,
        tracking=True, group_expand="_group_expand_states")
    state_sequence = fields.Integer(compute="_compute_state_sequence", store=True)
    last_contact_date = fields.Date(
        string="Last Contacted", tracking=True,
        help="Set when an email goes to this contact from here.")
    notes = fields.Text()
    color = fields.Integer(compute="_compute_color")

    _action_partner_uniq = models.Constraint(
        "unique(action_id, partner_id)",
        "This contact is already on this action's outreach list.")

    @api.depends("state")
    def _compute_state_sequence(self):
        order = [key for key, _label in OUTREACH_STATES]
        for row in self:
            row.state_sequence = order.index(row.state) if row.state in order else 0

    @api.depends("state")
    def _compute_color(self):
        colors = {"replied": 4, "follow_up": 2, "on_board": 10, "declined": 1}
        for row in self:
            row.color = colors.get(row.state, 0)

    def _group_expand_states(self, states, domain):
        return [key for key, _label in OUTREACH_STATES]

    # ------------------------------------------------------------------ team
    @api.model_create_multi
    def create(self, vals_list):
        rows = super().create(vals_list)
        rows._outreach_follow_assignee()
        return rows

    def write(self, vals):
        res = super().write(vals)
        if vals.get("user_id"):
            self._outreach_follow_assignee()
        return res

    def _outreach_follow_assignee(self):
        """The assigned teammate follows their rows, so a reply from the
        contact reaches them (Discuss inbox or email, as they prefer)."""
        for row in self.filtered("user_id"):
            row.message_subscribe(partner_ids=row.user_id.partner_id.ids)

    # ------------------------------------------------------------------ mail
    def _message_post_after_hook(self, message, msg_values):
        res = super()._message_post_after_hook(message, msg_values)
        comment = self.env.ref("mail.mt_comment", raise_if_not_found=False)
        for row in self:
            if not row.partner_id:
                continue
            sent_to_contact = (
                message.message_type == "comment"
                and message.subtype_id == comment
                and row.partner_id in message.partner_ids)
            reply_from_contact = (
                message.message_type == "email"
                and message.author_id == row.partner_id)
            if sent_to_contact:
                vals = {"last_contact_date": fields.Date.context_today(row)}
                if row.state == "to_contact":
                    vals["state"] = "contacted"
                row.write(vals)
            elif reply_from_contact and row.state in REPLY_MOVES_FROM:
                row.state = "replied"
        return res

    def _outreach_render(self, text):
        """Fill {first_name}, {name} and {my_name} into the action's message.
        Values are escaped, so a contact's name can't inject markup."""
        self.ensure_one()
        name = self.partner_id.name or ""
        values = {
            "{first_name}": escape(name.split()[0] if name.split() else name),
            "{name}": escape(name),
            "{my_name}": escape(self.env.user.name or ""),
        }
        text = Markup(text or "")
        for key, value in values.items():
            text = text.replace(key, value)
        return text

    def _outreach_attachments(self, res_model, res_id):
        """Copies of the action's email attachments for one email, so each
        message holds its own and removing one from the action later leaves
        what was sent intact."""
        self.ensure_one()
        return self.env["ir.attachment"].browse([
            attachment.sudo().copy({"res_model": res_model, "res_id": res_id}).id
            for attachment in self.action_id.outreach_attachment_ids])

    def action_send_email(self):
        """One contact: open the composer with the action's message filled in,
        to read over and adjust before it goes."""
        self.ensure_one()
        action = self.action_id
        ctx = {
            "default_model": self._name,
            "default_res_ids": self.ids,
            "default_composition_mode": "comment",
            "default_subject": action.outreach_subject or action.name,
            "default_partner_ids": self.partner_id.ids,
            "default_subtype_xmlid": "mail.mt_comment",
        }
        if action.outreach_body and not is_html_empty(action.outreach_body):
            ctx["default_body"] = self._outreach_render(action.outreach_body)
        if action.outreach_attachment_ids:
            ctx["default_attachment_ids"] = self._outreach_attachments(
                "mail.compose.message", 0).ids
        return {
            "type": "ir.actions.act_window",
            "name": _("Email %s", self.partner_id.name),
            "res_model": "mail.compose.message",
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "new",
            "context": ctx,
        }

    def action_send_intro(self):
        """Selected rows: send the action's message to each contact still to
        be contacted, each as its own email from the current user, with replies
        coming back to that row. Only your own rows, so nobody writes to a
        contact a teammate is handling."""
        mine = self.filtered(lambda r: r.user_id == self.env.user)
        if not mine:
            raise UserError(_("None of the selected contacts are assigned to you. "
                              "Only your own contacts can be emailed from here."))
        actions = mine.action_id
        for action in actions:
            if not action.outreach_subject or is_html_empty(action.outreach_body):
                raise UserError(_(
                    'Write the subject and message on "%s" (Outreach tab) first.', action.name))
        todo = mine.filtered(lambda r: r.state == "to_contact" and r.partner_id.email)
        for row in todo:
            row.message_post(
                body=row._outreach_render(row.action_id.outreach_body),
                subject=row.action_id.outreach_subject,
                partner_ids=row.partner_id.ids,
                attachment_ids=row._outreach_attachments(row._name, row.id).ids,
                message_type="comment",
                subtype_xmlid="mail.mt_comment",
            )
        skipped = len(self) - len(todo)
        message = _("%(sent)s email(s) sent.", sent=len(todo))
        if skipped:
            message += " " + _(
                "%(skipped)s skipped: not yours, already contacted, or no email address.",
                skipped=skipped)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "message": message,
                "type": "success" if todo else "warning",
                "sticky": False,
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }
