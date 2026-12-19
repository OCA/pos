from odoo import api, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    @api.model
    def _load_pos_data_read(self, records, config):
        read_records = super()._load_pos_data_read(records, config)
        group = self.env.ref(
            "pos_blind_session_closing.group_pos_close_session_amounts",
            raise_if_not_found=False,
        )
        if not group:
            return read_records
        authorized_ids = set(
            records.filtered(lambda emp: group.id in emp.user_id.all_group_ids.ids).ids
        )
        for employee in read_records:
            employee["_can_see_closing_amounts"] = employee["id"] in authorized_ids
        return read_records
