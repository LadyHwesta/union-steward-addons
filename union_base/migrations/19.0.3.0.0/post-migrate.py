# -*- coding: utf-8 -*-
"""Units now belong to a facility. Existing units get one facility per
contract employer (named after it), and members get their unit's facility."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Facility = env["union.facility"]
    by_employer = {}
    for unit in env["union.unit"].search([("facility_id", "=", False)]):
        employer = unit.contract_id.employer_id
        key = employer.id or 0
        if key not in by_employer:
            by_employer[key] = Facility.search([("employer_id", "=", employer.id)], limit=1) \
                if employer else Facility.browse()
            if not by_employer[key]:
                by_employer[key] = Facility.create({
                    "name": employer.name or "Main Facility",
                    "employer_id": employer.id or False,
                })
        unit.facility_id = by_employer[key]
    env.flush_all()
    cr.execute("""
        UPDATE res_partner p SET union_facility_id = u.facility_id
          FROM union_unit u
         WHERE p.bargaining_unit_id = u.id AND p.union_facility_id IS NULL
    """)
