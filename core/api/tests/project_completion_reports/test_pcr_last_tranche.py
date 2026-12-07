import json
from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from core.api.pcr_last_tranche import (
    LAST_TRANCHE_INDICATORS_WARNING,
    get_last_tranche_missing_indicators,
)
from core.api.tests.project_completion_reports.utils import fill_pcr_required_data
from core.api.views.project_completion_report.pcr_validation import (
    get_pcr_submission_errors,
)
from core.api.tests.factories import (
    MetaProjectFactory,
    PCRFactory,
    ProjectFactory,
    ProjectFieldFactory,
    ProjectSpecificFieldsFactory,
    ProjectStatusFactory,
)
from core.models.project import MetaProject
from core.models.project_completion_report import PCR, PCRProject

# pylint: disable=unused-argument,redefined-outer-name

pytestmark = pytest.mark.django_db

CREATE_URL = reverse("project-completion-report-list")
DEFAULTS_URL = reverse("project-completion-report-create-defaults")

FILLED = {
    "total_number_of_technicians_trained_actual": 10,
    "energy_savings_actual": Decimal("1.5"),
}


def _field(name, data_type="number", is_actual=True, sort_order=1):
    return ProjectFieldFactory.create(
        import_name=name,
        label=name.replace("_", " "),
        read_field_name=name,
        write_field_name=name,
        table="project",
        data_type=data_type,
        section="Impact",
        is_actual=is_actual,
        sort_order=sort_order,
    )


@pytest.fixture
def specific_fields():
    specific_fields = ProjectSpecificFieldsFactory.create()
    specific_fields.fields.set(
        [
            _field("total_number_of_technicians_trained_actual", sort_order=1),
            _field("energy_savings_actual", data_type="decimal", sort_order=2),
            # not checked: booleans, ratios (filled in the PCR), planned values
            _field("establishment_of_technician_certification_actual", "boolean"),
            _field("cost_effectiveness_actual", "decimal"),
            _field("total_number_of_technicians_trained", is_actual=False),
        ]
    )
    return specific_fields


@pytest.fixture
def mya():
    return MetaProjectFactory.create(type=MetaProject.MetaProjectType.MYA)


@pytest.fixture
def make_project(specific_fields, project_approved_status):
    def _make(meta_project, tranche, **kwargs):
        values = {"submission_status": project_approved_status, **kwargs}
        return ProjectFactory.create(
            meta_project=meta_project,
            tranche=tranche,
            cluster=specific_fields.cluster,
            project_type=specific_fields.type,
            sector=specific_fields.sector,
            **values,
        )

    return _make


@pytest.fixture
def client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


def _create_pcr(client, meta_project):
    return client.post(
        CREATE_URL,
        {
            "metadata": json.dumps({"meta_project_id": meta_project.id}),
            "files": [],
        },
        format="multipart",
    )


def _missing(meta_project):
    return {
        project["id"]: [item["field"] for item in project["missing_indicators"]]
        for project in get_last_tranche_missing_indicators(meta_project)
    }


class TestLastTrancheProjects:
    def test_all_filled(self, mya, make_project):
        make_project(mya, 1)
        make_project(mya, 2, **FILLED)
        # only the last tranche is checked
        assert _missing(mya) == {}

    def test_missing_indicators(self, mya, make_project):
        make_project(mya, 1, **FILLED)
        last = make_project(
            mya,
            2,
            total_number_of_technicians_trained_actual=0,
            establishment_of_technician_certification_actual=None,
            cost_effectiveness_actual=None,
        )
        # 0 is a value, booleans and ratios are ignored
        assert _missing(mya) == {last.id: ["energy_savings_actual"]}

    def test_all_projects_of_the_last_tranche(self, mya, make_project):
        make_project(mya, 2, **FILLED)
        first = make_project(mya, 2)
        second = make_project(mya, 2, energy_savings_actual=Decimal(1))
        assert _missing(mya) == {
            first.id: [
                "total_number_of_technicians_trained_actual",
                "energy_savings_actual",
            ],
            second.id: ["total_number_of_technicians_trained_actual"],
        }

    def test_not_approved_tranche_is_ignored(
        self, mya, make_project, project_submitted_status
    ):
        make_project(mya, 1, **FILLED)
        make_project(mya, 2, submission_status=project_submitted_status)
        assert _missing(mya) == {}

    @pytest.mark.parametrize("status_name", ["Closed", "Transferred"])
    def test_closed_and_transferred_are_ignored(self, mya, make_project, status_name):
        status = ProjectStatusFactory.create(name=status_name, code=status_name[:3])
        make_project(mya, 1, **FILLED)
        make_project(mya, 2, status=status)
        assert _missing(mya) == {}

    def test_mya_without_tranches_checks_all_projects(
        self, mya, make_project, project_closed_status, project_submitted_status
    ):
        make_project(mya, None, **FILLED)
        first = make_project(mya, None)
        second = make_project(mya, None, energy_savings_actual=Decimal(1))
        # not approved, closed and transferred projects are still ignored
        make_project(mya, None, submission_status=project_submitted_status)
        make_project(mya, None, status=project_closed_status)
        assert _missing(mya) == {
            first.id: [
                "total_number_of_technicians_trained_actual",
                "energy_savings_actual",
            ],
            second.id: ["total_number_of_technicians_trained_actual"],
        }

    def test_individual_project(self, make_project):
        meta_project = MetaProjectFactory.create(type=MetaProject.MetaProjectType.IND)
        project = make_project(meta_project, None)
        assert _missing(meta_project) == {
            project.id: [
                "total_number_of_technicians_trained_actual",
                "energy_savings_actual",
            ]
        }

    def test_project_without_specific_fields(self, mya, project_approved_status):
        ProjectFactory.create(
            meta_project=mya, tranche=1, submission_status=project_approved_status
        )
        assert _missing(mya) == {}


class TestEndpoints:
    def test_create_defaults_warning(self, client, mya, make_project):
        project = make_project(mya, 1, energy_savings_actual=Decimal(1))
        response = client.get(DEFAULTS_URL, {"meta_project_id": mya.id})
        # only a warning, the PCR can still be raised
        assert response.status_code == 200
        warning = response.data["last_tranche_warning"]
        assert warning["warning"] == LAST_TRANCHE_INDICATORS_WARNING
        assert warning["last_tranche_projects"] == [
            {
                "id": project.id,
                "code": project.code,
                "title": project.title,
                "tranche": 1,
                "missing_indicators": [
                    {
                        "field": "total_number_of_technicians_trained_actual",
                        "label": "total number of technicians trained actual",
                    }
                ],
            }
        ]

    def test_create_defaults_no_warning(self, client, mya, make_project):
        make_project(mya, 1, **FILLED)
        response = client.get(DEFAULTS_URL, {"meta_project_id": mya.id})
        assert response.status_code == 200
        assert response.data["last_tranche_warning"] is None

    def test_existing_pcr_warning(self, client, mya, make_project):
        make_project(mya, 1)
        pcr = PCRFactory.create(meta_project=mya)
        response = client.get(
            DEFAULTS_URL, {"meta_project_id": mya.id, "pcr_id": pcr.id}
        )
        assert response.status_code == 200
        assert response.data["last_tranche_warning"] is not None

    def test_create_allowed_with_missing_indicators(self, client, mya, make_project):
        make_project(mya, 1)
        response = _create_pcr(client, mya)
        assert response.status_code == 201
        assert PCR.objects.filter(meta_project=mya).exists()

    def test_create_allowed(self, client, mya, make_project):
        make_project(mya, 1, **FILLED)
        response = _create_pcr(client, mya)
        assert response.status_code == 201


class TestWorkflow:
    """
    The PCR can't be submitted or endorsed until the indicators are filled in.
    """

    @pytest.fixture
    def pcr(self, mya, make_project):
        project = make_project(mya, 1, energy_savings_actual=Decimal(1))
        pcr = PCR.objects.create(meta_project=mya)
        PCRProject.objects.create(pcr=pcr, project=project)
        return fill_pcr_required_data(pcr)

    def _post(self, client, pcr, action):
        return client.post(
            reverse(f"project-completion-report-{action}", args=[pcr.id])
        )

    def test_errors(self, pcr):
        errors = get_pcr_submission_errors(pcr)
        assert list(errors) == ["last_tranche_projects"]
        assert [
            item["field"]
            for item in errors["last_tranche_projects"][0]["missing_indicators"]
        ] == ["total_number_of_technicians_trained_actual"]

    def test_submit_blocked(self, client, pcr):
        response = self._post(client, pcr, "submit")
        assert response.status_code == 400
        assert response.data["error"] == (
            "PCR cannot be submitted, required data is missing in: "
            "Last tranche actual impact indicators."
        )
        assert "last_tranche_projects" in response.data["errors"]
        pcr.refresh_from_db()
        assert pcr.status == PCR.Status.DRAFT

    def test_endorse_blocked(self, client, pcr):
        PCR.objects.filter(pk=pcr.pk).update(version=2, status=PCR.Status.SUBMITTED)
        response = self._post(client, pcr, "endorse")
        assert response.status_code == 400
        assert "last_tranche_projects" in response.data["errors"]
        pcr.refresh_from_db()
        assert pcr.status == PCR.Status.SUBMITTED

    def test_submit_allowed_when_filled(self, client, pcr):
        pcr.meta_project.projects.update(total_number_of_technicians_trained_actual=1)
        response = self._post(client, pcr, "submit")
        assert response.status_code == 200
        assert response.data["status"] == PCR.Status.SUBMITTED
