# -*- coding: utf-8 -*-
from odoo import api, models

SYNC_FIELDS = {"bargaining_unit_id", "union_facility_id", "email", "name", "active", "employer_role"}


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _union_is_list_member(self):
        self.ensure_one()
        return bool(self.active and not self.employer_role and self.email_normalized
                    and (self.bargaining_unit_id or self.union_facility_id))

    def _union_sync_mailing_lists(self):
        """Put each partner on All Members and their unit's list, and on no
        other unit list. Only lists this module manages are touched, so
        lists people subscribe to themselves are left alone."""
        all_members = self.env.ref("union_mailing.list_all_members", raise_if_not_found=False)
        if not all_members:
            return
        managed = all_members | self.env["union.unit"].with_context(active_test=False).search(
            [("mailing_list_id", "!=", False)]).mapped("mailing_list_id")
        Contact = self.env["mailing.contact"].sudo()
        Subscription = self.env["mailing.subscription"].sudo()
        contacts = Contact.search([("union_partner_id", "in", self.ids)])
        for partner in self.with_context(active_test=False):
            contact = contacts.filtered(lambda c: c.union_partner_id == partner)[:1]
            if not partner._union_is_list_member():
                if contact:
                    contact.subscription_ids.filtered(lambda s: s.list_id in managed).unlink()
                continue
            if contact:
                if (contact.email, contact.name) != (partner.email, partner.name):
                    contact.write({"email": partner.email, "name": partner.name})
            else:
                contact = Contact.create({
                    "name": partner.name, "email": partner.email, "union_partner_id": partner.id})
            targets = all_members | partner.bargaining_unit_id.mailing_list_id
            stale = contact.subscription_ids.filtered(
                lambda s: s.list_id in managed and s.list_id not in targets)
            stale.unlink()
            subscriptions = contact.subscription_ids - stale
            unsubscribed = any(s.opt_out for s in subscriptions if s.list_id == all_members)
            for mailing_list in targets - subscriptions.list_id:
                Subscription.create({
                    "contact_id": contact.id, "list_id": mailing_list.id,
                    "opt_out": unsubscribed and mailing_list != all_members,
                })

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        partners.filtered(lambda p: p.bargaining_unit_id or p.union_facility_id)._union_sync_mailing_lists()
        return partners

    def write(self, vals):
        result = super().write(vals)
        if SYNC_FIELDS & set(vals):
            self._union_sync_mailing_lists()
        return result
