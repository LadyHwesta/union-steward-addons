from pytz import UTC

from odoo import _, api, models
from odoo.tools import format_date, format_time
from odoo.tools.translate import LazyTranslate

_lt = LazyTranslate(__name__)

WEEKS = 12
COLORS = {
    "opened": "#d1495b",
    "closed": "#1e8a4c",
    "weingarten": "#3d7dd8",
    "actions": "#c77d1c",
}
OPEN_OUTREACH = ("replied", "follow_up", "to_contact", "contacted")


class MyDay(models.AbstractModel):
    _inherit = "my.day"

    @api.model
    def _my_day_sections(self):
        sections = super()._my_day_sections()
        plan = [s for s in sections if s[0] == "plan"]
        attention = [s for s in sections if s[0] == "attention"]
        others = [s for s in sections if s[0] not in ("plan", "attention")]
        # Meetings and actions are dated, so they plan the day, under the
        # calendar; grievances and outreach lead the right-hand column.
        at = next((i + 1 for i, s in enumerate(plan) if s[1] == "todo"), len(plan))
        plan[at:at] = [("plan", "union_weingarten"), ("plan", "union_actions")]
        return ([("top", "union_activity")] + others + plan
                + [("attention", "union_grievances"), ("attention", "union_outreach")] + attention)

    @api.model
    def _my_day_section_options(self):
        options = super()._my_day_section_options()
        options.update({
            "union_activity": {"team": (True, _lt("Count the whole union's activity, not only mine"))},
            "union_grievances": {"team": (True, _lt("Show new grievances nobody is handling"))},
            "union_weingarten": {"team": (True, _lt("Show meeting requests with no steward yet"))},
            "union_actions": {"team": (True, _lt("Show planned actions with no organizer"))},
            "union_outreach": {"team": (True, _lt("Show contacts nobody is assigned to"))},
        })
        return options

    # ---- helpers ----

    def _union_steward_model(self, name):
        """The model, for stewards only (members never see these sections)."""
        if not self.env.user.has_group("union_base.group_union_steward"):
            return None
        return self._my_day_model(name)

    def _union_me(self):
        return self.env.user.partner_id

    def _union_take(self, model):
        if not self._union_me().is_steward and model != "union.outreach":
            return []
        return [self._my_day_button(_("Take"), "fa-hand-paper-o", model, "action_my_day_take",
                                    after="reload", style="primary")]

    # ---- the graph ----

    def _my_day_section_union_activity(self, today):
        Grievance = self._union_steward_model("union.grievance")
        Meeting = self._union_steward_model("union.weingarten_meeting")
        Action = self._union_steward_model("union.direct_action")
        if Grievance is None and Meeting is None and Action is None:
            return None
        everyone = self._my_day_team("union_activity")
        me = self._union_me()
        weeks = self._my_day_weeks(today, WEEKS)
        datasets = []

        def add(key, label, Model, date_field, domain):
            data = self._my_day_weekly(Model, date_field, domain, weeks)
            datasets.append({"key": key, "label": label, "data": data, "color": COLORS[key]})

        if Grievance is not None:
            mine = [] if everyone else [("steward_id", "=", me.id)]
            add("opened", _("Grievances opened"), Grievance, "create_date", mine)
            add("closed", _("Grievances closed"), Grievance, "date_closed", mine)
        if Meeting is not None:
            mine = [] if everyone else [("steward_ids", "in", me.id)]
            add("weingarten", _("Weingarten meetings"), Meeting, "scheduled_date",
                [("state", "=", "completed")] + mine)
        if Action is not None:
            mine = [] if everyone else ["|", "|", ("organizer_id", "=", me.id),
                                        ("team_user_ids", "in", self.env.uid),
                                        ("participant_ids", "in", me.id)]
            add("actions", _("Direct actions"), Action, "date", [("state", "=", "completed")] + mine)
        totals = ", ".join(f"{d['label']} {sum(d['data'])}" for d in datasets)
        summary = (_("Last %(weeks)s weeks, the whole union: %(totals)s.", weeks=WEEKS, totals=totals)
                   if everyone else
                   _("Last %(weeks)s weeks, yours: %(totals)s.", weeks=WEEKS, totals=totals))
        for dataset in datasets:
            dataset.pop("key")
        return {
            "title": _("Union activity") if everyone else _("My union activity"),
            "icon": "fa-line-chart", "color": "#2f5a4f", "count": 0, "items": [], "empty": "",
            "chart": {"labels": [label for _monday, label in weeks], "datasets": datasets,
                      "summary": summary},
            "note": summary,
        }

    # ---- the queues ----

    def _my_day_section_union_grievances(self, today):
        Grievance = self._union_steward_model("union.grievance")
        if Grievance is None:
            return None
        me = self._union_me()
        limit = self._my_day_limit("union_grievances")
        mine_domain = [("state", "=", "open"), ("steward_id", "=", me.id)]
        mine = Grievance.search(mine_domain, order="response_deadline_date asc nulls last, id", limit=limit)
        items = [self._union_grievance_item(g, today) for g in mine]
        note = ""
        if self._my_day_team("union_grievances"):
            new_domain = [("state", "=", "open"), ("steward_id", "=", False)]
            new = Grievance.search(new_domain, order="create_date desc, id desc",
                                   limit=max(0, limit - len(items)))
            take = self._union_take("union.grievance")
            items += [self._union_grievance_item(g, today, badge=_("New"), buttons=take) for g in new]
            waiting = Grievance.search_count(new_domain)
            note = _("%s nobody is handling yet", waiting) if waiting else ""
        return {
            "title": _("Grievances"), "icon": "fa-gavel", "color": "#d1495b",
            "count": Grievance.search_count(mine_domain), "items": items, "note": note,
            "empty": _("No open grievances for you, and none waiting."),
            "more": self._my_day_more(_("All my grievances"), "union.grievance", mine_domain,
                                      _("My Grievances")),
        }

    def _union_grievance_item(self, grievance, today, **extra):
        deadline = grievance.response_deadline_date
        overdue = bool(deadline and deadline < today)
        when = ""
        if deadline:
            when = (_("Was due %s", format_date(self.env, deadline, date_format="d MMM")) if overdue
                    else _("Due today") if deadline == today
                    else _("Due %s", format_date(self.env, deadline, date_format="d MMM")))
        meta = " · ".join(filter(None, [grievance.track_id.name, grievance.step_id.name,
                                        grievance.unit_id.display_name]))
        return self._my_day_item(grievance, name=grievance.partner_id.name, meta=meta,
                                 when=when, overdue=overdue, **extra)

    def _my_day_section_union_weingarten(self, today):
        Meeting = self._union_steward_model("union.weingarten_meeting")
        if Meeting is None:
            return None
        me = self._union_me()
        limit = self._my_day_limit("union_weingarten")
        coming = [("state", "in", ("requested", "scheduled", "rescheduled"))]
        mine_domain = coming + [("steward_ids", "in", me.id)]
        mine = Meeting.search(mine_domain, order="scheduled_date asc nulls last, id", limit=limit)
        items = [self._union_meeting_item(m, today) for m in mine]
        note = ""
        if self._my_day_team("union_weingarten"):
            new_domain = coming + [("steward_ids", "=", False)]
            new = Meeting.search(new_domain, order="scheduled_date asc nulls last, id",
                                 limit=max(0, limit - len(items)))
            take = self._union_take("union.weingarten_meeting")
            items += [self._union_meeting_item(m, today, badge=_("No steward"), buttons=take) for m in new]
            waiting = Meeting.search_count(new_domain)
            note = _("%s with no steward yet", waiting) if waiting else ""
        return {
            "title": _("Weingarten meetings"), "icon": "fa-shield", "color": "#3d7dd8",
            "count": Meeting.search_count(mine_domain), "items": items, "note": note,
            "empty": _("No meetings coming up for you."),
            "more": self._my_day_more(_("All my meetings"), "union.weingarten_meeting", mine_domain,
                                      _("My Weingarten Meetings")),
        }

    def _union_meeting_item(self, meeting, today, **extra):
        when, overdue, now = "", False, False
        if meeting.scheduled_date:
            day = self._my_day_local_date(meeting.scheduled_date)
            when = (_("Today %s", format_time(self.env, meeting.scheduled_date, tz=self._my_day_tz().zone,
                                              time_format="short")) if day == today
                    else format_date(self.env, day, date_format="EEE d MMM"))
            overdue = day < today
            now = day == today
        elif meeting.state == "requested":
            when = _("Not scheduled")
        meta = " · ".join(filter(None, [meeting.subject, meeting.location]))
        return self._my_day_item(meeting, name=meeting.partner_id.name, meta=meta, when=when,
                                 overdue=overdue, now=now, **extra)

    def _my_day_local_date(self, utc_naive):
        """A stored (UTC) datetime's date in the user's time zone."""
        return UTC.localize(utc_naive).astimezone(self._my_day_tz()).date()

    def _my_day_section_union_actions(self, today):
        Action = self._union_steward_model("union.direct_action")
        if Action is None:
            return None
        me = self._union_me()
        limit = self._my_day_limit("union_actions")
        start, _end = self._my_day_bounds(today)
        coming = [("state", "=", "planned"), "|", ("date", "=", False), ("date", ">=", start)]
        mine_domain = coming + ["|", "|", ("organizer_id", "=", me.id),
                                ("team_user_ids", "in", self.env.uid), ("participant_ids", "in", me.id)]
        mine = Action.search(mine_domain, order="date asc nulls last, id", limit=limit)
        items = [self._union_action_item(a, today) for a in mine]
        note = ""
        if self._my_day_team("union_actions"):
            new_domain = coming + [("organizer_id", "=", False), ("id", "not in", mine.ids)]
            new = Action.search(new_domain, order="date asc nulls last, id",
                                limit=max(0, limit - len(items)))
            take = self._union_take("union.direct_action")
            items += [self._union_action_item(a, today, badge=_("No organizer"), buttons=take) for a in new]
            waiting = Action.search_count(new_domain)
            note = _("%s with no organizer", waiting) if waiting else ""
        return {
            "title": _("Direct actions"), "icon": "fa-bullhorn", "color": "#c77d1c",
            "count": Action.search_count(mine_domain), "items": items, "note": note,
            "empty": _("No actions coming up for you."),
            "more": self._my_day_more(_("All my actions"), "union.direct_action", mine_domain,
                                      _("My Direct Actions")),
        }

    def _union_action_item(self, action, today, **extra):
        when, now = "", False
        if action.date:
            day = self._my_day_local_date(action.date)
            when = (_("Today %s", format_time(self.env, action.date, tz=self._my_day_tz().zone,
                                              time_format="short")) if day == today
                    else format_date(self.env, day, date_format="EEE d MMM"))
            now = day == today
        kind = dict(action._fields["action_type"]._description_selection(self.env)).get(action.action_type, "")
        return self._my_day_item(action, name=action.name, meta=kind, when=when, now=now, **extra)

    def _my_day_section_union_outreach(self, today):
        Row = self._union_steward_model("union.outreach")
        if Row is None:
            return None
        limit = self._my_day_limit("union_outreach")
        mine_domain = [("user_id", "=", self.env.uid), ("state", "in", OPEN_OUTREACH),
                       ("action_id.state", "=", "planned")]
        rows = Row.search(mine_domain)
        # Replies first (someone is waiting on you), then follow-ups, then the rest.
        rows = rows.sorted(lambda r: (OPEN_OUTREACH.index(r.state), r.partner_name or ""))[:limit]
        items = [self._union_outreach_item(r) for r in rows]
        note = ""
        if self._my_day_team("union_outreach"):
            new_domain = [("user_id", "=", False), ("state", "=", "to_contact"),
                          ("action_id.state", "=", "planned")]
            new = Row.search(new_domain, order="partner_name, id", limit=max(0, limit - len(items)))
            take = self._union_take("union.outreach")
            items += [self._union_outreach_item(r, badge=_("Unassigned"), buttons=take) for r in new]
            waiting = Row.search_count(new_domain)
            note = _("%s nobody is assigned to", waiting) if waiting else ""
        return {
            "title": _("Outreach"), "icon": "fa-users", "color": "#2a9d8f",
            "count": Row.search_count(mine_domain), "items": items, "note": note,
            "empty": _("No outreach contacts waiting on you."),
            "more": self._my_day_more(_("My outreach"), "union.outreach", mine_domain, _("My Outreach")),
        }

    def _union_outreach_item(self, row, **extra):
        state = dict(row._fields["state"]._description_selection(self.env)).get(row.state, "")
        if row.state == "replied" and "badge" not in extra:
            extra["badge"] = state
        meta = " · ".join(filter(None, [row.action_id.name, "" if row.state == "replied" else state]))
        when = (format_date(self.env, row.last_contact_date, date_format="d MMM")
                if row.last_contact_date else "")
        return self._my_day_item(row, name=row.partner_name, meta=meta, when=when,
                                 overdue=row.state == "replied", **extra)
