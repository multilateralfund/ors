import importlib
import io
from datetime import timedelta

import openpyxl
import pytest
from django.apps import apps
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from core.api.tests.factories import (
    AgencyFactory,
    CountryFactory,
    MetaProjectFactory,
    ProjectFactory,
    ProjectSubmissionStatusFactory,
    UserFactory,
)
from core.api.tests.project_completion_reports.utils import fill_pcr_required_data
from core.api.utils import log_pcr_history
from core.models.project_completion_report import PCR, PCRHistory, PCRProject

# pylint: disable=unused-argument,redefined-outer-name

pytestmark = pytest.mark.django_db

HISTORY_DESCRIPTION_CREATE = "PCR created"
HISTORY_DESCRIPTION_SAVE = "PCR saved"
HISTORY_DESCRIPTION_SUBMIT = "PCR initial submission"
HISTORY_DESCRIPTION_RESUBMIT = "PCR resubmission after revision"
HISTORY_DESCRIPTION_SEND_BACK = "PCR sent back to Lead Agency for revision"
HISTORY_DESCRIPTION_SEND_BACK_ENDORSED = (
    "Endorsed PCR unlocked and sent back to Lead Agency for revision"
)
HISTORY_DESCRIPTION_ENDORSE = "PCR endorsed"

LOG_URL = reverse("pcr-metaprojects-submission-log")
EXPORT_URL = reverse("pcr-metaprojects-export-submission-log")


def _user(group_name, agency=None):
    user = UserFactory(agency=agency, first_name="Jane", last_name="Doe")
    user.groups.add(Group.objects.get(name=group_name))
    return user


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _create_pcr(umbrella_code, country_name, agency):
    meta_project = MetaProjectFactory.create(
        umbrella_code=umbrella_code,
        country=CountryFactory.create(name=country_name),
        lead_agency=agency,
    )
    ProjectFactory.create(
        meta_project=meta_project,
        country=meta_project.country,
        agency=agency,
        lead_agency=agency,
        metacode=umbrella_code,
        submission_status=ProjectSubmissionStatusFactory(name="Approved"),
    )
    pcr = PCR.objects.create(meta_project=meta_project)
    for project in meta_project.projects.all():
        PCRProject.objects.create(pcr=pcr, project=project)
    return fill_pcr_required_data(pcr)


@pytest.fixture
def lead_agency():
    return AgencyFactory(name="UNDP")


@pytest.fixture
def secretariat():
    return _user("PCR - Secretariat")


@pytest.fixture
def client(secretariat):
    return _client(secretariat)


@pytest.fixture
def pcr(secretariat, lead_agency):
    pcr = _create_pcr("ABC/FOA", "Narnia", lead_agency)
    log_pcr_history(pcr, secretariat, HISTORY_DESCRIPTION_CREATE)
    return pcr


def _post(client, pcr, action):
    response = client.post(
        reverse(f"project-completion-report-{action.replace('_', '-')}", args=[pcr.id])
    )
    assert response.status_code == 200, response.data
    return response


def _run_workflow(pcr, submitter_client, secretariat_client):
    # a save is not listed in the submission log
    log_pcr_history(pcr, UserFactory(), HISTORY_DESCRIPTION_SAVE)
    _post(submitter_client, pcr, "submit")
    _post(secretariat_client, pcr, "send_back_for_revision")
    _post(submitter_client, pcr, "submit")
    _post(secretariat_client, pcr, "endorse")
    _post(secretariat_client, pcr, "send_back_for_revision")


def _rows(response):
    return [
        (row["description"], row["status"], row["version"], row["lock_action"])
        for row in response.data["results"]
    ]


def _export_rows(response):
    wb = openpyxl.load_workbook(io.BytesIO(b"".join(response.streaming_content)))
    sheet = wb["PCR submission log"]
    return [list(row) for row in sheet.iter_rows(values_only=True)]


def test_submission_log_lists_workflow_events(client, pcr, lead_agency):
    submitter_client = _client(_user("PCR - Submitter", lead_agency))
    _run_workflow(pcr, submitter_client, client)

    response = client.get(LOG_URL, {"limit": 10, "offset": 0})

    assert response.status_code == 200
    assert response.data["count"] == 6
    # the most recent first
    assert _rows(response) == [
        (HISTORY_DESCRIPTION_SEND_BACK_ENDORSED, "Revision", 3, "Unlocked"),
        (HISTORY_DESCRIPTION_ENDORSE, "Endorsed", 3, None),
        (HISTORY_DESCRIPTION_RESUBMIT, "Submitted", 2, "Locked"),
        (HISTORY_DESCRIPTION_SEND_BACK, "Revision", 2, "Unlocked"),
        (HISTORY_DESCRIPTION_SUBMIT, "Submitted", 2, "Locked"),
        (HISTORY_DESCRIPTION_CREATE, "Draft", 1, None),
    ]
    row = response.data["results"][0]
    assert row["pcr_id"] == pcr.id
    assert row["meta_project_id"] == pcr.meta_project_id
    assert row["umbrella_code"] == "ABC/FOA"
    assert row["country"] == "Narnia"
    assert row["lead_agency"] == "UNDP"
    assert row["user"]["first_name"] == "Jane"
    assert row["current_status"] == "Revision"
    assert row["current_version"] == 3


def test_submission_log_applies_listing_filters(client, pcr, lead_agency):
    other_pcr = _create_pcr("XYZ/REF", "Gondor", AgencyFactory(name="UNEP"))
    log_pcr_history(other_pcr, UserFactory(), HISTORY_DESCRIPTION_CREATE)

    response = client.get(LOG_URL, {"country_id": other_pcr.meta_project.country_id})
    assert [row["pcr_id"] for row in response.data] == [other_pcr.id]

    response = client.get(LOG_URL, {"lead_agency_id": lead_agency.id})
    assert [row["pcr_id"] for row in response.data] == [pcr.id]

    response = client.get(LOG_URL, {"pcr_status": "Draft"})
    assert {row["pcr_id"] for row in response.data} == {pcr.id, other_pcr.id}


def test_submission_log_ordering(client, pcr):
    other_pcr = _create_pcr("AAA/REF", "Gondor", AgencyFactory(name="UNEP"))
    log_pcr_history(other_pcr, UserFactory(), HISTORY_DESCRIPTION_CREATE)
    # the other PCR event is the most recent
    PCRHistory.objects.filter(pcr=pcr).update(
        created_at=timezone.now() - timedelta(days=1)
    )

    response = client.get(LOG_URL)
    assert [row["umbrella_code"] for row in response.data] == ["AAA/REF", "ABC/FOA"]

    response = client.get(LOG_URL, {"ordering": "created_at"})
    assert [row["umbrella_code"] for row in response.data] == ["ABC/FOA", "AAA/REF"]

    response = client.get(LOG_URL, {"ordering": "-country"})
    assert [row["country"] for row in response.data] == ["Narnia", "Gondor"]

    # unknown fields are ignored
    response = client.get(LOG_URL, {"ordering": "description"})
    assert [row["umbrella_code"] for row in response.data] == ["AAA/REF", "ABC/FOA"]


@pytest.mark.parametrize(
    "group_name",
    [
        "PCR - Viewer",
        "PCR - Inputter",
        "PCR - Submitter",
        "PCR - Secretariat",
        "PCR - Full access",
    ],
)
def test_submission_log_pcr_view_access(pcr, lead_agency, group_name):
    client = _client(_user(group_name, lead_agency))

    response = client.get(LOG_URL)
    assert response.status_code == 200
    assert [row["pcr_id"] for row in response.data] == [pcr.id]
    assert client.get(EXPORT_URL).status_code == 200


def test_submission_log_without_pcr_view_access(pcr):
    client = _client(UserFactory())

    assert client.get(LOG_URL).status_code == 403
    assert client.get(EXPORT_URL).status_code == 403


def test_submission_log_agency_users_see_own_pcrs(client, pcr, lead_agency):
    other_pcr = _create_pcr("XYZ/REF", "Gondor", AgencyFactory(name="UNEP"))
    log_pcr_history(other_pcr, UserFactory(), HISTORY_DESCRIPTION_CREATE)
    viewer_client = _client(_user("PCR - Viewer", lead_agency))

    response = viewer_client.get(LOG_URL)
    assert [row["pcr_id"] for row in response.data] == [pcr.id]

    rows = _export_rows(viewer_client.get(EXPORT_URL))
    assert [row[1] for row in rows[1:]] == ["ABC/FOA"]

    # the secretariat sees all the PCRs
    response = client.get(LOG_URL)
    assert {row["pcr_id"] for row in response.data} == {pcr.id, other_pcr.id}


def test_submission_log_pcr_editable(client, pcr, lead_agency):
    def _editable(user_client):
        return [row["pcr_editable"] for row in user_client.get(LOG_URL).data]

    inputter_client = _client(_user("PCR - Inputter", lead_agency))
    viewer_client = _client(_user("PCR - Viewer", lead_agency))

    assert _editable(inputter_client) == [True]
    assert _editable(viewer_client) == [False]
    # the secretariat can't edit a draft PCR
    assert _editable(client) == [False]

    # an endorsed PCR is not editable, in any of its events
    submitter_client = _client(_user("PCR - Submitter", lead_agency))
    _post(submitter_client, pcr, "submit")
    _post(client, pcr, "endorse")
    full_access_client = _client(_user("PCR - Full access"))
    assert set(_editable(full_access_client)) == {False}
    assert set(_editable(inputter_client)) == {False}


def test_submission_log_anonymous(pcr):
    assert APIClient().get(LOG_URL).status_code == 403


def test_export_submission_log(client, pcr, lead_agency):
    submitter_client = _client(_user("PCR - Submitter", lead_agency))
    _post(submitter_client, pcr, "submit")

    response = client.get(EXPORT_URL, {"ordering": "created_at"})

    assert response.status_code == 200
    rows = _export_rows(response)
    assert rows[0] == [
        "Date",
        "Metacode",
        "Country",
        "Lead agency",
        "Event",
        "Status",
        "Version",
        "Locked/Unlocked",
        "User",
    ]
    assert len(rows) == 3
    assert rows[1][1:] == [
        "ABC/FOA",
        "Narnia",
        "UNDP",
        HISTORY_DESCRIPTION_CREATE,
        "Draft",
        1,
        None,
        "Jane Doe",
    ]
    assert rows[2][4:8] == [HISTORY_DESCRIPTION_SUBMIT, "Submitted", 2, "Locked"]


def test_migration_backfills_history_status_version(pcr):
    user = UserFactory()
    descriptions = [
        # pcr fixture: "PCR created"
        "PCR saved",
        "PCR initial submission",
        # the descriptions used before the statuses were renamed
        "Adjustment requested from Lead Agency",
        "PCR resubmission after adjustments",
        "PCR approved",
        "Endorsed PCR unlocked and sent back to Lead Agency for revision",
        "PCR resubmission after revision",
        "PCR endorsed",
    ]
    for description in descriptions:
        PCRHistory.objects.create(pcr=pcr, user=user, description=description)
    PCRHistory.objects.update(status=None, version=None)

    migration = importlib.import_module(
        "core.migrations.0353_pcr_history_status_version"
    )
    migration.backfill_history_status_version(apps, None)

    assert list(
        PCRHistory.objects.filter(pcr=pcr)
        .order_by("created_at", "id")
        .values_list("status", "version")
    ) == [
        ("Draft", 1),
        ("Draft", 1),
        ("Submitted", 2),
        ("Revision", 2),
        ("Submitted", 2),
        ("Endorsed", 3),
        ("Revision", 3),
        ("Submitted", 3),
        ("Endorsed", 3),
    ]
