from datetime import date, timedelta
import io

from django.urls import reverse
from core.api.tests.base import BaseTest

from core.api.tests.factories import (
    AnnualAgencyProjectReportFactory,
    AnnualProgressReportFactory,
    AnnualProjectReportFactory,
    MeetingFactory,
    ProjectFactory,
    MetaProjectFactory,
    PCRFactory,
    PCRProjectFactory,
    ProjectStatusFactory,
)
from core.models import MetaProject, Project
from core.models.meeting import Meeting
from core.models.project_completion_report import PCR
import openpyxl
import pytest

# pylint: disable=too-many-arguments,too-many-locals,too-many-statements

pytestmark = pytest.mark.django_db


@pytest.fixture(name="_setup_pcr_meta_project_list")
def setup_pcr_meta_project_list(
    new_agency,
    other_agency,
    agency,
    country_ro,
    country_europe,
    new_country,
    project_approved_status,
    project_draft_status,
    project_cluster_kip,
    project_cluster_kpp,
    project_type,
    new_project_type,
    sector,
    sector_other,
    subsector,
    subsector_other_sector_other,
    project_completed_status,
    project_financially_completed_status,
):
    country_ro.parent = country_europe
    country_ro.save()
    meta_project1 = MetaProjectFactory(
        country=new_country,
        umbrella_code="xyz1",
        cluster=project_cluster_kip,
        ad_hoc_pcr=True,
    )
    meta_project2 = MetaProjectFactory(
        country=country_ro,
        umbrella_code="xyz2",
        cluster=project_cluster_kpp,
        ad_hoc_pcr=False,
    )
    pcr2 = PCRFactory(meta_project=meta_project2, submission_date="2026-08-08")

    projects = []
    project1 = ProjectFactory.create(
        title="Project 1",
        agency=agency,
        sector=sector,
        category="Individual",
        lead_agency=agency,
        project_type=project_type,
        country=new_country,
        meta_project=meta_project1,
        submission_status=project_approved_status,
        metacode=meta_project1.umbrella_code,
        cluster=project_cluster_kip,
        status=project_completed_status,
        lead_agency_submitting_on_behalf=True,
    )
    project1.subsectors.add(*[subsector_other_sector_other, subsector])
    projects.append(project1)
    project2 = ProjectFactory.create(
        title="Project 2",
        agency=new_agency,
        lead_agency=other_agency,
        sector=sector_other,
        category="Multi-year agreement",
        country=country_ro,
        project_type=new_project_type,
        meta_project=meta_project2,
        submission_status=project_approved_status,
        metacode=meta_project2.umbrella_code,
        cluster=project_cluster_kpp,
        status=project_financially_completed_status,
        lead_agency_submitting_on_behalf=True,
    )
    project2.subsectors.add(*[subsector_other_sector_other])
    projects.append(project2)
    PCRProjectFactory(pcr=pcr2, project=project2)
    project3 = ProjectFactory.create(
        title="Project 3",
        agency=new_agency,
        lead_agency=other_agency,
        category="Multi-year agreement",
        country=country_ro,
        sector=sector_other,
        project_type=new_project_type,
        meta_project=meta_project2,
        submission_status=project_draft_status,
        metacode=meta_project2.umbrella_code,
        cluster=project_cluster_kpp,
    )
    projects.append(project3)

    return projects


class TestPCRMetaprojectsViewSet(BaseTest):

    url = reverse("pcr-metaprojects-list")

    def test_list(self, admin_user, _setup_pcr_meta_project_list):
        projects = _setup_pcr_meta_project_list
        self.client.force_authenticate(user=admin_user)
        response = self.client.get(self.url)
        assert response.status_code == 200
        assert len(response.data) == 2
        assert response.data[0]["id"] == projects[0].meta_project_id
        clusters = {
            meta_project["id"]: (meta_project["cluster"], meta_project["cluster_id"])
            for meta_project in response.data
        }
        for project in projects[:2]:
            meta_cluster = project.meta_project.cluster
            assert clusters[project.meta_project_id] == (
                meta_cluster.name,
                meta_cluster.id,
            )

    def test_search(self, admin_user, _setup_pcr_meta_project_list):
        projects = _setup_pcr_meta_project_list
        Project.objects.filter(id=projects[0].id).update(
            code="NWC/PHA/90/INV/01", legacy_code="NWC/PHA/45/INV/101"
        )
        Project.objects.filter(id=projects[1].id).update(
            code="ROM/HAL/91/TAS/02", legacy_code="ROM/HAL/50/TAS/202"
        )
        meta_project1_id = projects[0].meta_project_id
        meta_project2_id = projects[1].meta_project_id
        self.client.force_authenticate(user=admin_user)

        def search(term):
            response = self.client.get(self.url, {"search": term})
            assert response.status_code == 200
            return [meta_project["id"] for meta_project in response.data]

        # country name
        assert search("romania") == [meta_project2_id]
        # current KMS code, full or partial
        assert search("NWC/PHA/90/INV/01") == [meta_project1_id]
        assert search("hal/91") == [meta_project2_id]
        # legacy code
        assert search("NWC/PHA/45/INV/101") == [meta_project1_id]
        assert search("ROM/HAL/50") == [meta_project2_id]
        # umbrella code
        assert search("xyz1") == [meta_project1_id]
        # title, as before
        assert search("Project 2") == [meta_project2_id]
        assert not search("no such project")

    def test_retrieve_includes_inventory_calculated_project_values(
        self,
        admin_user,
        project_approved_status,
        project_financially_completed_status,
    ):
        meta_project = MetaProjectFactory(umbrella_code="PCR-CALC")
        project = ProjectFactory.create(
            meta_project=meta_project,
            metacode=meta_project.umbrella_code,
            submission_status=project_approved_status,
            status=project_financially_completed_status,
            total_fund=1000.0,
            fund_transferred=250.0,
            total_phase_out_odp_tonnes=12.5,
            total_phase_out_co2_tonnes=3456.0,
            date_approved=date(2024, 1, 31),
        )

        older_progress = AnnualProgressReportFactory(year=2024, endorsed=True)
        older_agency_report = AnnualAgencyProjectReportFactory(
            progress_report=older_progress
        )
        AnnualProjectReportFactory(
            project=project,
            report=older_agency_report,
            date_actual_completion=date(2024, 5, 31),
            consumption_phased_out_odp=1.0,
            production_phased_out_odp=2.0,
            consumption_phased_out_co2=100.0,
            production_phased_out_co2=200.0,
        )

        newer_progress = AnnualProgressReportFactory(year=2025, endorsed=True)
        newer_agency_report = AnnualAgencyProjectReportFactory(
            progress_report=newer_progress
        )
        AnnualProjectReportFactory(
            project=project,
            report=newer_agency_report,
            date_actual_completion=date(2025, 6, 30),
            consumption_phased_out_odp=3.5,
            production_phased_out_odp=4.5,
            consumption_phased_out_co2=1000.0,
            production_phased_out_co2=2500.0,
        )

        draft_progress = AnnualProgressReportFactory(year=2026, endorsed=False)
        draft_agency_report = AnnualAgencyProjectReportFactory(
            progress_report=draft_progress
        )
        AnnualProjectReportFactory(
            project=project,
            report=draft_agency_report,
            date_actual_completion=date(2026, 7, 31),
            consumption_phased_out_odp=99.0,
            production_phased_out_odp=99.0,
            consumption_phased_out_co2=9999.0,
            production_phased_out_co2=9999.0,
        )

        self.client.force_authenticate(user=admin_user)
        response = self.client.get(
            reverse("pcr-metaprojects-detail", args=[meta_project.id])
        )

        assert response.status_code == 200
        project_data = response.data["projects"][0]
        assert project_data["date_approved"] == "2024-01-31"
        assert project_data["actual_date_of_completion"] == "2025-06-30"
        assert project_data["funds_approved"] == 1000.0
        assert project_data["odp_phase_out_approved"] == "12.500000000000000"
        assert project_data["odp_phase_out_actual"] == 8.0
        assert project_data["hfc_phase_down_co2_approved"] == "3456.000000000000000"
        assert project_data["hfc_phase_down_co2_actual"] == 3500.0

    def test_date_of_completion_and_total_funding(
        self, admin_user, project_approved_status
    ):
        meta_project = MetaProjectFactory(
            umbrella_code="PCR-DATE", type=MetaProject.MetaProjectType.MYA
        )
        agency_report = AnnualAgencyProjectReportFactory(
            progress_report=AnnualProgressReportFactory(year=2025, endorsed=True)
        )
        for completion_date, total_fund, support_cost_psc in [
            (date(2025, 6, 30), 1000.0, 70.0),
            (date(2025, 9, 15), 500.0, None),
            (None, None, 35.0),
        ]:
            project = ProjectFactory.create(
                meta_project=meta_project,
                metacode=meta_project.umbrella_code,
                submission_status=project_approved_status,
                total_fund=total_fund,
                support_cost_psc=support_cost_psc,
            )
            if completion_date:
                AnnualProjectReportFactory(
                    project=project,
                    report=agency_report,
                    date_actual_completion=completion_date,
                )

        self.client.force_authenticate(user=admin_user)
        response = self.client.get(
            reverse("pcr-metaprojects-detail", args=[meta_project.id])
        )

        assert response.status_code == 200
        assert response.data["date_of_completion"] == "2025-09-15"
        assert response.data["total_funding"] == 1605.0

    def test_status(
        self,
        admin_user,
        project_approved_status,
        project_ongoing_status,
        project_completed_status,
    ):
        transferred_status = ProjectStatusFactory.create(name="Transferred", code="TRF")
        ind_meta_project = MetaProjectFactory(
            umbrella_code="PCR-IND", type=MetaProject.MetaProjectType.IND
        )
        ProjectFactory.create(
            meta_project=ind_meta_project,
            metacode=ind_meta_project.umbrella_code,
            submission_status=project_approved_status,
            status=project_ongoing_status,
        )
        mya_meta_project = MetaProjectFactory(
            umbrella_code="PCR-MYA", type=MetaProject.MetaProjectType.MYA
        )
        for status in [project_completed_status, transferred_status]:
            ProjectFactory.create(
                meta_project=mya_meta_project,
                metacode=mya_meta_project.umbrella_code,
                submission_status=project_approved_status,
                status=status,
            )

        self.client.force_authenticate(user=admin_user)

        def get_status(meta_project):
            response = self.client.get(
                reverse("pcr-metaprojects-detail", args=[meta_project.id])
            )
            assert response.status_code == 200
            return response.data["status"]

        assert get_status(ind_meta_project) == "Ongoing"
        assert get_status(mya_meta_project) == "Completed"

        ProjectFactory.create(
            meta_project=mya_meta_project,
            metacode=mya_meta_project.umbrella_code,
            submission_status=project_approved_status,
            status=project_ongoing_status,
        )
        assert get_status(mya_meta_project) == "Not completed"

    def test_financially_completed_is_completed(
        self,
        admin_user,
        project_approved_status,
        project_ongoing_status,
        project_completed_status,
    ):
        financially_completed_status = ProjectStatusFactory.create(
            name="Financially completed", code="FIN"
        )
        mya_meta_project = MetaProjectFactory(
            umbrella_code="PCR-FIN", type=MetaProject.MetaProjectType.MYA
        )
        for status in [project_completed_status, financially_completed_status]:
            ProjectFactory.create(
                meta_project=mya_meta_project,
                metacode=mya_meta_project.umbrella_code,
                submission_status=project_approved_status,
                status=status,
            )
        ongoing_meta_project = MetaProjectFactory(
            umbrella_code="PCR-ONG", type=MetaProject.MetaProjectType.MYA
        )
        for status in [financially_completed_status, project_ongoing_status]:
            ProjectFactory.create(
                meta_project=ongoing_meta_project,
                metacode=ongoing_meta_project.umbrella_code,
                submission_status=project_approved_status,
                status=status,
            )

        self.client.force_authenticate(user=admin_user)
        response = self.client.get(
            reverse("pcr-metaprojects-detail", args=[mya_meta_project.id])
        )
        assert response.data["status"] == "Completed"
        response = self.client.get(
            reverse("pcr-metaprojects-detail", args=[ongoing_meta_project.id])
        )
        assert response.data["status"] == "Not completed"

        def get_ids(completed_only):
            response = self.client.get(self.url, {"completed_only": completed_only})
            assert response.status_code == 200
            return {meta_project["id"] for meta_project in response.data}

        assert mya_meta_project.id in get_ids("Yes")
        assert ongoing_meta_project.id not in get_ids("Yes")
        assert ongoing_meta_project.id in get_ids("No")

    def test_pcr_approved_in_latest_meeting(self, admin_user, project_approved_status):
        today = date.today()
        MeetingFactory(
            date=today - timedelta(days=65),
            end_date=today - timedelta(days=60),
            status=Meeting.MeetingStatus.COMPLETED,
        )
        MeetingFactory(
            date=today - timedelta(days=10),
            end_date=today - timedelta(days=5),
            status=Meeting.MeetingStatus.COMPLETED,
        )
        meta_projects = {}
        for code, approval_date in [
            ("PCR-LATEST", today - timedelta(days=30)),
            ("PCR-PREVIOUS", today - timedelta(days=60)),
            ("PCR-NOT-APPROVED", None),
        ]:
            meta_project = MetaProjectFactory(umbrella_code=code)
            ProjectFactory.create(
                meta_project=meta_project,
                metacode=code,
                submission_status=project_approved_status,
            )
            PCRFactory(
                meta_project=meta_project,
                version=3 if approval_date else 1,
                status=PCR.Status.ENDORSED if approval_date else PCR.Status.DRAFT,
                approval_date=approval_date,
            )
            meta_projects[code] = (meta_project, approval_date)

        self.client.force_authenticate(user=admin_user)
        response = self.client.get(self.url, {"limit": 100})
        assert response.status_code == 200
        rows = {row["umbrella_code"]: row for row in response.data["results"]}

        for code, expected in [
            ("PCR-LATEST", True),
            ("PCR-PREVIOUS", False),
            ("PCR-NOT-APPROVED", False),
        ]:
            meta_project, approval_date = meta_projects[code]
            assert rows[code]["pcr_approval_date"] == (
                approval_date.isoformat() if approval_date else None
            )
            assert rows[code]["pcr_approved_in_latest_meeting"] is expected

            response = self.client.get(
                reverse("pcr-metaprojects-detail", args=[meta_project.id])
            )
            assert response.data["pcr_approved_in_latest_meeting"] is expected

    def test_filters(
        self,
        admin_user,
        _setup_pcr_meta_project_list,
        agency,
        country_europe,
        country_ro,
        project_cluster_kip,
        new_project_type,
        sector,
        subsector,
        subsector_other_sector_other,
        project_completed_status,
        project_financially_completed_status,
        new_agency,
    ):
        projects = _setup_pcr_meta_project_list
        projects[2].status = project_financially_completed_status
        projects[2].save()
        self.client.force_authenticate(user=admin_user)

        # region
        response = self.client.get(self.url, {"region_id": country_europe.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # cooperating agencies
        response = self.client.get(self.url, {"cooperating_agency_id": new_agency.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # agency
        response = self.client.get(self.url, {"agency_id": agency.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        # country
        response = self.client.get(self.url, {"country_id": country_ro.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # lead agency
        response = self.client.get(self.url, {"lead_agency_id": agency.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        # cluster
        response = self.client.get(self.url, {"cluster_id": project_cluster_kip.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        # type
        response = self.client.get(self.url, {"project_type_id": new_project_type.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # sector
        response = self.client.get(self.url, {"sector_id": sector.id})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        # subsectors
        response = self.client.get(self.url, {"subsectors": [subsector.id]})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        response = self.client.get(
            self.url, {"subsectors": [subsector_other_sector_other.id]}
        )
        assert response.status_code == 200
        assert len(response.data) == 2
        assert response.data[0]["id"] == projects[0].meta_project.id
        assert response.data[1]["id"] == projects[1].meta_project.id

        # category
        response = self.client.get(self.url, {"category": "Multi-year agreement"})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # operationally completed
        response = self.client.get(
            self.url,
            {
                "status_id": [
                    project_completed_status.id,
                    project_financially_completed_status.id,
                ]
            },
        )
        assert response.status_code == 200
        assert len(response.data) == 2
        assert response.data[0]["id"] == projects[0].meta_project.id
        assert response.data[1]["id"] == projects[1].meta_project.id

        # pcr due

        # TODO: test PCR due once the condition is implemented

        # ad-hoc PCR
        response = self.client.get(self.url, {"ad_hoc_pcr": "Yes"})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        response = self.client.get(self.url, {"ad_hoc_pcr": "No"})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        # pcr submitted
        response = self.client.get(self.url, {"pcr_submitted": "Yes"})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[1].meta_project.id

        response = self.client.get(self.url, {"pcr_submitted": "No"})
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        # pcr submission date

        project1 = projects[0]
        pcr1 = PCRFactory(
            meta_project=project1.meta_project, submission_date="2026-07-08"
        )
        PCRProjectFactory(pcr=pcr1, project=project1)

        response = self.client.get(
            self.url,
            {
                "pcr_submission_date_before": "2026-07-24",
                "pcr_submission_date_after": "2026-06-24",
            },
        )
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["id"] == projects[0].meta_project.id

        response = self.client.get(
            self.url,
            {
                "pcr_submission_date_before": "2026-08-24",
                "pcr_submission_date_after": "2026-06-24",
            },
        )
        assert response.status_code == 200
        assert len(response.data) == 2
        assert response.data[0]["id"] == projects[0].meta_project.id
        assert response.data[1]["id"] == projects[1].meta_project.id

    def test_list_filters(
        self,
        admin_user,
        new_country,
        country_ro,
        project_cluster_kip,
        _setup_pcr_meta_project_list,
    ):
        projects = _setup_pcr_meta_project_list
        meta_project_pcr_due = projects[1].meta_project
        meta_project_pcr_due.pcr_due = True
        meta_project_pcr_due.save()

        url = reverse("pcr-metaprojects-list-filters")
        self.client.force_authenticate(user=admin_user)

        def get_country_ids(params):
            response = self.client.get(url, params)
            assert response.status_code == 200
            return sorted(country["id"] for country in response.data["country"])

        assert get_country_ids({"pcr_due": "No"}) == [new_country.id]
        assert get_country_ids({"pcr_due": "Yes"}) == [country_ro.id]

        # union of the PCR due and not PCR due listings
        assert get_country_ids({"pcr_due": "No", "pcr_due_union": "true"}) == sorted(
            [new_country.id, country_ro.id]
        )
        response = self.client.get(url, {"pcr_due_union": "true"})
        assert response.data["completed_only"] == [
            {"id": "Yes", "name": "Completed"},
            {"id": "No", "name": "Not completed"},
        ]
        assert response.data["pcr_due"] == [
            {"id": "Yes", "name": "Yes"},
            {"id": "No", "name": "No"},
        ]
        assert response.data["ad_hoc_pcr"] == [
            {"id": "Yes", "name": "Yes"},
            {"id": "No", "name": "No"},
        ]
        response = self.client.get(url, {"pcr_due": "No"})
        assert response.data["completed_only"] == [{"id": "Yes", "name": "Completed"}]
        assert response.data["pcr_due"] == [{"id": "No", "name": "No"}]

        response = self.client.get(url, {"pcr_due_union": "true", "ad_hoc_pcr": "Yes"})
        assert response.data["ad_hoc_pcr"] == [{"id": "Yes", "name": "Yes"}]

        # the other filters are still applied
        assert get_country_ids(
            {
                "pcr_due": "Yes",
                "pcr_due_union": "true",
                "cluster_id": project_cluster_kip.id,
            }
        ) == [new_country.id]

        # search is applied as in the listing
        assert get_country_ids({"pcr_due_union": "true", "search": "Project 2"}) == [
            country_ro.id
        ]
        response = self.client.get(self.url, {"search": "Project 2"})
        assert response.status_code == 200
        assert [meta_project["id"] for meta_project in response.data] == [
            meta_project_pcr_due.id
        ]

    def test_export_pcr_due(
        self, admin_user, agency, project_approved_status, _setup_pcr_meta_project_list
    ):
        projects = _setup_pcr_meta_project_list
        meta_project_due = projects[0].meta_project
        meta_project_due.pcr_due = True
        meta_project_due.pcr_due_date = date(2026, 9, 1)
        meta_project_due.save()
        meta_project_not_due = projects[1].meta_project
        meta_project_not_due.pcr_due = False
        meta_project_not_due.save()

        self.client.force_authenticate(user=admin_user)
        url = reverse("pcr-metaprojects-export-pcr-due")
        # pcr_due is always forced to 'Yes'
        response = self.client.get(url, {"pcr_due": "No"})
        assert response.status_code == 200

        wb = openpyxl.load_workbook(io.BytesIO(b"".join(response.streaming_content)))
        rows = [list(row) for row in wb["PCR due"].iter_rows(values_only=True)]
        assert rows[0] == [
            "Metacode",
            "Title",
            "Country",
            "Lead agency",
            "Cooperating agencies",
            "Ad-hoc PCR",
            "Status",
            "Date completed",
            "PCR due",
        ]
        assert len(rows) == 2
        assert rows[1][0] == meta_project_due.umbrella_code
        assert rows[1][1] == "Project 1"
        assert rows[1][2] == meta_project_due.country.name
        assert rows[1][3] == (
            meta_project_due.lead_agency.name if meta_project_due.lead_agency else None
        )
        # individual meta projects have no cooperating agencies
        assert rows[1][4] is None
        assert rows[1][5] == "Yes"
        # individual meta projects have the status of their project
        assert rows[1][6] == (projects[0].status.name if projects[0].status else None)
        assert rows[1][8] == "01.09.2026"

        # the listing filters are applied
        response = self.client.get(url, {"search": "Project 2"})
        assert response.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(b"".join(response.streaming_content)))
        assert len(list(wb["PCR due"].iter_rows(values_only=True))) == 1

        # MYA meta projects list the agencies of their projects
        meta_project_mya = projects[1].meta_project
        meta_project_mya.type = MetaProject.MetaProjectType.MYA
        meta_project_mya.pcr_due = True
        meta_project_mya.save()
        ProjectFactory.create(
            title="Project 4",
            agency=agency,
            category="Multi-year agreement",
            meta_project=meta_project_mya,
            submission_status=project_approved_status,
            metacode=meta_project_mya.umbrella_code,
        )
        response = self.client.get(url)
        assert response.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(b"".join(response.streaming_content)))
        rows = {
            row[0]: row for row in wb["PCR due"].iter_rows(min_row=2, values_only=True)
        }
        assert rows[meta_project_mya.umbrella_code][4] == "/".join(
            sorted([agency.name, projects[1].agency.name])
        )
        # MYA meta projects are Completed only if all their projects are
        mya_completed = all(
            project.status
            and project.status.name in MetaProject.COMPLETED_PROJECT_STATUSES
            for project in meta_project_mya.projects.all()
        )
        assert rows[meta_project_mya.umbrella_code][6] == (
            "Completed" if mya_completed else "Not completed"
        )

    def test_set_pcr_or_ad_hoc(self, admin_user):
        self.client.force_authenticate(user=admin_user)
        url = reverse("pcr-metaprojects-set-pcr-or-ad-hoc")
        meta_project = MetaProjectFactory(
            umbrella_code="PCR-CALC", pcr_due=False, ad_hoc_pcr=False
        )
        project1 = ProjectFactory.create(
            meta_project=meta_project,
            metacode=meta_project.umbrella_code,
        )
        project2 = ProjectFactory.create(
            meta_project=meta_project,
            metacode=meta_project.umbrella_code,
        )
        data = {
            "meta_projects": [
                meta_project.id,
            ],
            "ad_hoc_pcr": True,
        }
        response = self.client.post(url, data, format="json")
        assert response.status_code == 200
        project1.refresh_from_db()
        project2.refresh_from_db()
        assert project1.ad_hoc_pcr is True
        assert project2.ad_hoc_pcr is True
        meta_project.refresh_from_db()
        meta_project.ad_hoc_pcr = False
        meta_project.save()

        data = {
            "meta_projects": [
                meta_project.id,
            ],
            "pcr_due": True,
        }

        response = self.client.post(url, data, format="json")
        assert response.status_code == 200
        meta_project.refresh_from_db()
        assert meta_project.pcr_due is True

    def test_list_includes_projects_pending_approval(
        self,
        admin_user,
        project_approved_status,
        project_submitted_status,
        project_draft_status,
    ):
        meta_project = MetaProjectFactory(
            umbrella_code="PCR-MYA", type=MetaProject.MetaProjectType.MYA
        )
        approved_project = ProjectFactory(
            meta_project=meta_project, submission_status=project_approved_status
        )
        submitted_project = ProjectFactory(
            meta_project=meta_project, submission_status=project_submitted_status
        )
        ProjectFactory(
            meta_project=meta_project, submission_status=project_draft_status
        )
        # not listed, as none of its projects is approved
        pending_meta_project = MetaProjectFactory(umbrella_code="PCR-PENDING")
        ProjectFactory(
            meta_project=pending_meta_project,
            submission_status=project_submitted_status,
        )
        self.client.force_authenticate(user=admin_user)

        response = self.client.get(self.url)
        assert response.status_code == 200
        assert [row["umbrella_code"] for row in response.data] == ["PCR-MYA"]
        assert sorted(
            (project["id"], project["submission_status"])
            for project in response.data[0]["projects"]
        ) == [
            (approved_project.id, "Approved"),
            (submitted_project.id, "Submitted"),
        ]

        url = reverse("pcr-metaprojects-detail", args=[meta_project.id])
        response = self.client.get(url)
        assert response.status_code == 200
        assert sorted(project["id"] for project in response.data["projects"]) == [
            approved_project.id,
            submitted_project.id,
        ]

    def test_list_ordering(self, admin_user, project_approved_status):
        for code, pcr_due in [("PCR-A", False), ("PCR-B", True), ("PCR-C", False)]:
            ProjectFactory(
                meta_project=MetaProjectFactory(umbrella_code=code, pcr_due=pcr_due),
                submission_status=project_approved_status,
            )
        self.client.force_authenticate(user=admin_user)

        def _codes(params):
            response = self.client.get(self.url, params)
            assert response.status_code == 200
            return [row["umbrella_code"] for row in response.data]

        # the PCR due meta projects first by default
        assert _codes({}) == ["PCR-B", "PCR-A", "PCR-C"]
        assert _codes({"ordering": "-pcr_due"}) == ["PCR-B", "PCR-A", "PCR-C"]
        assert _codes({"ordering": "pcr_due"}) == ["PCR-A", "PCR-C", "PCR-B"]
        assert _codes({"ordering": "-umbrella_code"}) == ["PCR-C", "PCR-B", "PCR-A"]
        # unknown fields are ignored
        assert _codes({"ordering": "title"}) == ["PCR-B", "PCR-A", "PCR-C"]
