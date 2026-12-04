# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Lists for the units and members already there."""
    units = env["union.unit"].with_context(active_test=False).search([("mailing_list_id", "=", False)])
    units._union_create_mailing_lists()
    env["res.partner"].search([
        "|", ("bargaining_unit_id", "!=", False), ("union_facility_id", "!=", False),
    ])._union_sync_mailing_lists()
