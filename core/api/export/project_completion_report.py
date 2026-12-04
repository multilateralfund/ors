from datetime import date

from django.utils import timezone

from core.api.export.base import BaseWriter


class PCRDueWriter(BaseWriter):
    """
    Writes the PCR due listing. The records are the serialized meta projects
    (PCRMetaProjectSerializer), so the values match the ones in the listing.
    """

    header_row_start_idx = 1

    def __init__(self, wb):
        headers = [
            {
                "id": "metacode",
                "headerName": "Metacode",
                "method": lambda record: record["umbrella_code"],
            },
            {
                "id": "title",
                "headerName": "Title",
                # only individual meta projects have the title in the listing
                "method": lambda record: (
                    record["projects"][0]["title"]
                    if record["type"] == "Individual" and record["projects"]
                    else None
                ),
                "column_width": 50,
            },
            {
                "id": "country",
                "headerName": "Country",
                "method": lambda record: record["country"],
            },
            {
                "id": "lead_agency",
                "headerName": "Lead agency",
                "method": lambda record: record["lead_agency"],
            },
            {
                "id": "cooperating_agencies",
                "headerName": "Cooperating agencies",
                # only multi-year meta projects have cooperating agencies
                "method": lambda record: (
                    "/".join(
                        sorted(
                            {
                                project["agency"]
                                for project in record["projects"]
                                if project["agency"]
                            }
                        )
                    )
                    if record["type"] == "Multi-year agreement"
                    else None
                ),
                "column_width": 30,
            },
            {
                "id": "ad_hoc_pcr",
                "headerName": "Ad-hoc PCR",
                "method": lambda record: "Yes" if record["ad_hoc_pcr"] else "No",
            },
            {
                "id": "status",
                "headerName": "Status",
                # the project status for individual meta projects,
                # Completed/Not completed for MYAs, as in the listing
                "method": lambda record: record["status"],
            },
            {
                "id": "date_of_completion",
                "headerName": "Date completed",
                "method": lambda record: record["date_of_completion"],
                "type": "date",
            },
            {
                "id": "pcr_due_date",
                "headerName": "PCR due",
                "method": lambda record: record["pcr_due_date"],
                "type": "date",
            },
        ]
        sheet = wb.create_sheet("PCR due")
        super().__init__(sheet, headers)

    def write_data(self, data):
        for row_idx, record in enumerate(data, start=self.header_row_end_idx + 1):
            for header in self.headers.values():
                value = header["method"](record)
                if header.get("type") == "date" and value:
                    # serialized dates are ISO formatted strings
                    value = date.fromisoformat(value).strftime("%d.%m.%Y")

                self._write_record_cell(
                    row_idx,
                    header["column"],
                    value,
                    align=header.get("align", "left"),
                )


def _user_display_name(user):
    full_name = f"{user.first_name} {user.last_name}".strip()
    return full_name or user.username


class PCRSubmissionEventLogWriter(BaseWriter):
    """
    Writes the PCR submission log, one row per PCR history event
    (PCRHistory instances, with the user and the PCR meta project selected).
    """

    header_row_start_idx = 1

    def __init__(self, wb):
        headers = [
            {
                "id": "date",
                "headerName": "Date",
                "method": lambda record: timezone.localtime(record.created_at).strftime(
                    "%d.%m.%Y %H:%M"
                ),
                "column_width": 20,
            },
            {
                "id": "metacode",
                "headerName": "Metacode",
                "method": lambda record: record.pcr.meta_project.umbrella_code,
            },
            {
                "id": "country",
                "headerName": "Country",
                "method": lambda record: (
                    record.pcr.meta_project.country.name
                    if record.pcr.meta_project.country
                    else None
                ),
            },
            {
                "id": "lead_agency",
                "headerName": "Lead agency",
                "method": lambda record: (
                    record.pcr.meta_project.lead_agency.name
                    if record.pcr.meta_project.lead_agency
                    else None
                ),
            },
            {
                "id": "event",
                "headerName": "Event",
                "method": lambda record: record.description,
                "column_width": 50,
            },
            {
                "id": "status",
                "headerName": "Status",
                "method": lambda record: record.status,
            },
            {
                "id": "version",
                "headerName": "Version",
                "method": lambda record: record.version,
                "align": "center",
            },
            {
                "id": "lock_action",
                "headerName": "Locked/Unlocked",
                "method": lambda record: record.lock_action,
            },
            {
                "id": "user",
                "headerName": "User",
                "method": lambda record: _user_display_name(record.user),
                "column_width": 25,
            },
        ]
        sheet = wb.create_sheet("PCR submission log")
        super().__init__(sheet, headers)

    def write_data(self, data):
        for row_idx, record in enumerate(data, start=self.header_row_end_idx + 1):
            for header in self.headers.values():
                self._write_record_cell(
                    row_idx,
                    header["column"],
                    header["method"](record),
                    align=header.get("align", "left"),
                )
