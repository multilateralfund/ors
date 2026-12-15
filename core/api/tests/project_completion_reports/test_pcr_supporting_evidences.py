import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.serializers.json import DjangoJSONEncoder
from django.urls import reverse
from rest_framework.test import APIClient

from core.api.tests.factories import (
    AgencyFactory,
    MetaProjectFactory,
    PCRSupportingEvidenceSectionFactory,
    ProjectFactory,
)
from core.models.project_completion_report import (
    PCR,
    PCRProject,
    PCRSupportingEvidence,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(name="client")
def _client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture(name="agency")
def _agency():
    return AgencyFactory.create()


def _create_pcr(agency):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project, agency=agency, lead_agency=agency
    )
    pcr = PCR.objects.create(meta_project=meta_project)
    PCRProject.objects.create(pcr=pcr, project=project)
    return pcr


@pytest.fixture(name="pcr")
def _pcr(agency):
    return _create_pcr(agency)


@pytest.fixture(name="file_evidence")
def _file_evidence(pcr, agency):
    return PCRSupportingEvidence.objects.create(
        pcr=pcr,
        agency=agency,
        section=PCRSupportingEvidenceSectionFactory.create(),
        filename="evidence.pdf",
        file=SimpleUploadedFile("evidence.pdf", b"%PDF-evidence"),
    )


def _save_evidences(client, pcr, evidences, files=None):
    response = client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {"supporting_evidences": evidences}, cls=DjangoJSONEncoder
            ),
            "files": files or [],
        },
        format="multipart",
    )
    assert response.status_code == 200, response.data
    return response


def _saved_file_payload(evidence, **changes):
    # as sent back by the frontend: the file is not uploaded again and the
    # link is the URL of the file
    return {
        "id": evidence.id,
        "agency_id": evidence.agency_id,
        "section_id": evidence.section_id,
        "filename": evidence.filename,
        "link": f"https://example.com{evidence.file.url}",
        **changes,
    }


def test_change_section_keeps_the_file(client, pcr, file_evidence):
    new_section = PCRSupportingEvidenceSectionFactory.create()

    response = _save_evidences(
        client, pcr, [_saved_file_payload(file_evidence, section_id=new_section.id)]
    )

    evidence = pcr.supporting_evidences.get()
    assert evidence.id == file_evidence.id
    assert evidence.section_id == new_section.id
    assert evidence.file.read() == b"%PDF-evidence"
    # the link sent for a file is not stored
    assert evidence.link is None
    assert response.data["supporting_evidences"][0]["download_url"]


def test_change_section_to_empty(client, pcr, file_evidence):
    _save_evidences(client, pcr, [_saved_file_payload(file_evidence, section_id=None)])

    evidence = pcr.supporting_evidences.get()
    assert evidence.id == file_evidence.id
    assert evidence.section_id is None
    assert evidence.file


def test_change_agency(client, pcr, file_evidence):
    other_agency = AgencyFactory.create()

    _save_evidences(
        client, pcr, [_saved_file_payload(file_evidence, agency_id=other_agency.id)]
    )

    evidence = pcr.supporting_evidences.get()
    assert evidence.id == file_evidence.id
    assert evidence.agency_id == other_agency.id
    assert evidence.file


def test_change_link(client, pcr, agency):
    evidence = PCRSupportingEvidence.objects.create(
        pcr=pcr, agency=agency, link="https://example.com/old"
    )

    _save_evidences(
        client,
        pcr,
        [
            {
                "id": evidence.id,
                "agency_id": agency.id,
                "link": "https://example.com/new",
            }
        ],
    )

    evidence.refresh_from_db()
    assert evidence.link == "https://example.com/new"
    assert pcr.supporting_evidences.count() == 1


def test_upload_and_remove(client, pcr, agency, file_evidence):
    section = PCRSupportingEvidenceSectionFactory.create()

    _save_evidences(
        client,
        pcr,
        [{"agency_id": agency.id, "section_id": section.id, "filename": "new.pdf"}],
        files=[SimpleUploadedFile("new.pdf", b"%PDF-new")],
    )

    evidence = pcr.supporting_evidences.get()
    assert evidence.id != file_evidence.id
    assert evidence.filename == "new.pdf"
    assert evidence.file.read() == b"%PDF-new"


def test_without_id_matched_by_agency_section_and_filename(client, pcr, file_evidence):
    payload = _saved_file_payload(file_evidence)
    del payload["id"]

    _save_evidences(client, pcr, [payload])

    evidence = pcr.supporting_evidences.get()
    assert evidence.id == file_evidence.id
    assert evidence.file


def test_evidence_of_another_pcr_is_not_changed(client, pcr, agency):
    other_pcr = _create_pcr(agency)
    other_evidence = PCRSupportingEvidence.objects.create(
        pcr=other_pcr, agency=agency, link="https://example.com/other"
    )

    _save_evidences(
        client,
        pcr,
        [
            {
                "id": other_evidence.id,
                "agency_id": agency.id,
                "link": "https://example.com/changed",
            }
        ],
    )

    other_evidence.refresh_from_db()
    assert other_evidence.pcr_id == other_pcr.id
    assert other_evidence.link == "https://example.com/other"
    # saved as a new evidence of the PCR
    evidence = pcr.supporting_evidences.get()
    assert evidence.link == "https://example.com/changed"
