from odoo import _, models
from odoo.exceptions import UserError


def _my_steward(env):
    partner = env.user.partner_id
    if not partner.is_steward:
        raise UserError(_("Only a steward can take this. Tick \"Is a Union Steward\" on your contact first."))
    return partner


def _taken(who):
    raise UserError(_("%(who)s has already taken this.", who=who))


class UnionGrievanceTake(models.Model):
    _inherit = "union.grievance"

    def action_my_day_take(self):
        """My Day's Take: you handle it, unless someone already does."""
        me = _my_steward(self.env)
        for grievance in self:
            if grievance.steward_id and grievance.steward_id != me:
                _taken(grievance.steward_id.name)
            grievance.steward_id = me
        return True


class UnionWeingartenTake(models.Model):
    _inherit = "union.weingarten_meeting"

    def action_my_day_take(self):
        me = _my_steward(self.env)
        for meeting in self:
            if meeting.steward_ids and me not in meeting.steward_ids:
                _taken(", ".join(meeting.steward_ids.mapped("name")))
            meeting.steward_ids = [(4, me.id)]
        return True


class UnionDirectActionTake(models.Model):
    _inherit = "union.direct_action"

    def action_my_day_take(self):
        me = _my_steward(self.env)
        for action in self:
            if action.organizer_id and action.organizer_id != me:
                _taken(action.organizer_id.name)
            action.organizer_id = me
        return True


class UnionOutreachTake(models.Model):
    _inherit = "union.outreach"

    def action_my_day_take(self):
        for row in self:
            if row.user_id and row.user_id != self.env.user:
                _taken(row.user_id.name)
            row.user_id = self.env.user
        return True
