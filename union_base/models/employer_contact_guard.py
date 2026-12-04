# -*- coding: utf-8 -*-
"""Employer HR and management contacts are people to email, never insiders.

They never get a login (so no portal or internal access), never follow
anything (so a steward's "Send message" never reaches them by accident),
and are never filled into a message's recipients for you (Odoo 19 adds
suggested recipients, including whoever wrote last, to "To" by default).
Writing to them is always deliberate: type them into "To".
"""
from odoo import api, models
from odoo.exceptions import UserError, ValidationError


def _employer_partners(env, partner_ids):
    if not partner_ids:
        return env["res.partner"]
    return env["res.partner"].sudo().with_context(active_test=False).search(
        [("id", "in", list(partner_ids)), ("employer_role", "!=", False)])


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.constrains("partner_id")
    def _check_not_employer_contact(self):
        for user in self:
            if user.partner_id.employer_role:
                raise ValidationError(self.env._(
                    "%s is an employer HR or management contact. They can be "
                    "emailed from grievances and meetings, but can't have a "
                    "login or portal access.", user.partner_id.name))


class MailFollowers(models.Model):
    _inherit = "mail.followers"

    def _insert_followers(self, res_model, res_ids, partner_ids, subtypes=None,
                          customer_ids=None, check_existing=True, existing_policy="skip"):
        employer = _employer_partners(self.env, partner_ids)
        if employer:
            partner_ids = [pid for pid in partner_ids if pid not in employer.ids]
            if subtypes:
                subtypes = {pid: st for pid, st in subtypes.items() if pid not in employer.ids}
        return super()._insert_followers(
            res_model, res_ids, partner_ids, subtypes=subtypes, customer_ids=customer_ids,
            check_existing=check_existing, existing_policy=existing_policy)


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    def message_subscribe(self, partner_ids=None, subtype_ids=None):
        """Adding one by hand says why it didn't happen, rather than quietly
        doing nothing."""
        employer = _employer_partners(self.env, partner_ids)
        if employer:
            raise UserError(self.env._(
                "%s can't follow records: employer HR and management contacts "
                "are never followers, so internal messages can't reach them. "
                "To write to them, add them to \"To\" on the message itself.",
                ", ".join(employer.mapped("name"))))
        return super().message_subscribe(partner_ids=partner_ids, subtype_ids=subtype_ids)


class Base(models.AbstractModel):
    _inherit = "base"

    def _message_get_suggested_recipients_batch(self, reply_discussion=False, reply_message=None,
                                                no_create=True, primary_email=False,
                                                additional_partners=None):
        result = super()._message_get_suggested_recipients_batch(
            reply_discussion=reply_discussion, reply_message=reply_message, no_create=no_create,
            primary_email=primary_email, additional_partners=additional_partners)
        if reply_message:
            # Reply on one of their own emails: answering them is the point.
            return result
        partner_ids = {r.get("partner_id") for recs in result.values() for r in recs if r.get("partner_id")}
        employer = _employer_partners(self.env, partner_ids)
        emails = set()
        if any(not r.get("partner_id") and r.get("email") for recs in result.values() for r in recs):
            emails = {e.lower() for e in self.env["res.partner"].sudo().with_context(active_test=False).search(
                [("employer_role", "!=", False), ("email_normalized", "!=", False)]).mapped("email_normalized")}
        for res_id, recipients in result.items():
            result[res_id] = [
                r for r in recipients
                if r.get("partner_id") not in employer.ids
                and not (not r.get("partner_id") and (r.get("email") or "").strip().lower() in emails)
            ]
        return result
