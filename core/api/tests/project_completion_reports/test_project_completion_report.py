# pylint: disable=too-many-lines
import json
from decimal import Decimal
from datetime import datetime, timezone as dt_timezone, date
import pytest
from unittest.mock import patch

from django.core.serializers.json import DjangoJSONEncoder
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from rest_framework import serializers
from rest_framework.test import APIClient

from core.api.tests.factories import (
    AgencyFactory,
    AnnualAgencyProjectReportFactory,
    AnnualProgressReportFactory,
    AnnualProjectReportFactory,
    CountryFactory,
    MetaProjectFactory,
    PCRRootCausesOfDelayFactory,
    PCRLearnedLessonCategoryFactory,
    PCRFactory,
    PCRGoalFactory,
    PCRProjectFactory,
    PCRProjectEnterpriseFactory,
    PCRDelayClusterFactory,
    PCRSupportingEvidenceSectionFactory,
    ProjectClusterFactory,
    ProjectFactory,
    ProjectSectorFactory,
    ProjectSubSectorFactory,
    ProjectTypeFactory,
    SubstanceFactory,
)
from core.models.annual_project_report import AnnualProgressReport
from core.models.country import Country
from core.models.project import MetaProject, Project
from core.models.project_completion_report import (
    PCR,
    PCRProject,
    PCRProjectEnterprise,
    PCRSupportingEvidence,
    PCRSustainableDevelopmentGoal,
)
from core.models.project_pcr_exclusion import ProjectPCRRequiredExclusionRule

# pylint: disable=too-many-locals,unused-argument,too-many-statements,too-many-arguments

pytestmark = pytest.mark.django_db


def _results(response):
    if isinstance(response.data, dict) and "results" in response.data:
        return response.data["results"]
    return response.data


def _create_pcr_project(project, created_at):
    if not project.meta_project_id:
        project.meta_project = MetaProjectFactory.create(type=project.category)
        project.save(update_fields=["meta_project"])

    pcr = PCR.objects.create(
        meta_project=project.meta_project,
        financial_figures_status=PCR.FinancialFiguresStatus.FINAL,
        project_goal_achieved=PCR.ProjectGoalAchieved.YES,
        rating=PCR.Rating.SATISFACTORY_PLANNED,
        completed_by=PCR.CompletedBy.LEAD_AGENCY,
    )
    pcr_project = PCRProject.objects.create(
        pcr=pcr,
        project=project,
    )
    PCRProject.objects.filter(pk=pcr_project.pk).update(date_created=created_at)
    pcr_project.refresh_from_db()
    return pcr_project


def _pcr_project_payload(project, **overrides):
    payload = {
        "project_id": project.id,
    }
    payload.update(overrides)
    return payload


@pytest.fixture(name="pcr_listing_data")
def _pcr_listing_data():
    region_a = CountryFactory.create(
        name="PCR Region A", location_type=Country.LocationType.REGION
    )
    region_b = CountryFactory.create(
        name="PCR Region B", location_type=Country.LocationType.REGION
    )
    country_a = CountryFactory.create(name="PCR Country A", parent=region_a)
    country_b = CountryFactory.create(name="PCR Country B", parent=region_b)
    lead_agency_a = AgencyFactory.create(name="PCR Lead Agency A", code="PLA")
    lead_agency_b = AgencyFactory.create(name="PCR Lead Agency B", code="PLB")
    coop_agency_a = AgencyFactory.create(name="PCR Coop Agency A", code="PCA")
    coop_agency_b = AgencyFactory.create(name="PCR Coop Agency B", code="PCB")
    cluster_a = ProjectClusterFactory.create(name="PCR Cluster A", code="PCLA")
    cluster_b = ProjectClusterFactory.create(name="PCR Cluster B", code="PCLB")
    type_a = ProjectTypeFactory.create(name="PCR Type A", code="PTA")
    type_b = ProjectTypeFactory.create(name="PCR Type B", code="PTB")
    sector_a = ProjectSectorFactory.create(name="PCR Sector A", code="PSA")
    sector_b = ProjectSectorFactory.create(name="PCR Sector B", code="PSB")
    subsector_a = ProjectSubSectorFactory.create(
        name="PCR Subsector A", code="PSUA", sector=sector_a
    )
    subsector_b = ProjectSubSectorFactory.create(
        name="PCR Subsector B", code="PSUB", sector=sector_b
    )

    project_a = ProjectFactory.create(
        title="Unique Alpha Completion Title",
        metacode="PCR-META-001",
        category=Project.Category.IND,
        meta_project=MetaProjectFactory.create(
            type=Project.Category.IND, ad_hoc_pcr=False
        ),
        country=country_a,
        agency=coop_agency_a,
        lead_agency=lead_agency_a,
        lead_agency_submitting_on_behalf=True,
        cluster=cluster_a,
        project_type=type_a,
        sector=sector_a,
    )
    project_a.subsectors.set([subsector_a])

    project_b = ProjectFactory.create(
        title="Unique Beta Completion Title",
        metacode="PCR-META-002",
        category=Project.Category.MYA,
        meta_project=MetaProjectFactory.create(
            type=Project.Category.MYA, ad_hoc_pcr=False
        ),
        country=country_b,
        agency=coop_agency_b,
        lead_agency=lead_agency_b,
        lead_agency_submitting_on_behalf=False,
        cluster=cluster_b,
        project_type=type_b,
        sector=sector_b,
    )
    project_b.subsectors.set([subsector_b])

    pcr_project_a = _create_pcr_project(
        project_a, datetime(2026, 5, 15, 10, 0, tzinfo=dt_timezone.utc)
    )
    pcr_project_b = _create_pcr_project(
        project_b, datetime(2026, 6, 15, 10, 0, tzinfo=dt_timezone.utc)
    )
    pcr_exclusion_rule = ProjectPCRRequiredExclusionRule.objects.create(
        name="PCR listing excluded type"
    )
    pcr_exclusion_rule.types.set([type_b])

    return {
        "pcr_project_a": pcr_project_a,
        "pcr_project_b": pcr_project_b,
        "project_a": project_a,
        "project_b": project_b,
        "region_a": region_a,
        "country_a": country_a,
        "lead_agency_a": lead_agency_a,
        "coop_agency_a": coop_agency_a,
        "coop_agency_b": coop_agency_b,
        "cluster_a": cluster_a,
        "type_a": type_a,
        "sector_a": sector_a,
        "subsector_a": subsector_a,
    }


@pytest.fixture(name="client")
def _client():
    return APIClient()


@pytest.fixture(name="url")
def _url():
    return reverse("project-completion-report-list")


def test_pcr_project_list_response_shape(client, url, admin_user, pcr_listing_data):
    client.force_authenticate(user=admin_user)

    response = client.get(url)

    assert response.status_code == 200
    rows = _results(response)
    row = next(
        item
        for item in rows
        if item["project_metacode"] == pcr_listing_data["project_a"].metacode
    )
    row_without_cooperating_agency = next(
        item
        for item in rows
        if item["project_metacode"] == pcr_listing_data["project_b"].metacode
    )
    assert row["project_id"] == pcr_listing_data["project_a"].id
    assert row["pcr_id"] == pcr_listing_data["pcr_project_a"].pcr_id
    assert row["country"] == "PCR Country A"
    assert row["lead_agency"] == "PCR Lead Agency A"
    assert row["cooperating_agencies"] == ["PCR Coop Agency A"]
    assert row["cooperating_agency_ids"] == [pcr_listing_data["coop_agency_a"].id]
    assert row_without_cooperating_agency["cooperating_agencies"] == []
    assert row_without_cooperating_agency["cooperating_agency_ids"] == []
    assert row["cluster"] == "PCR Cluster A"
    assert row["type"] == "PCR Type A"
    assert row["sector"] == "PCR Sector A"
    assert row["subsector"] == "PCR Subsector A"
    assert row["title"] == "Unique Alpha Completion Title"
    assert row["category"] == Project.Category.IND
    assert row["pcr_due"] is True
    assert row["pcr_submission_date"].startswith("2026-05-15T10:00:00")


def test_pcr_project_list_pagination(client, url, admin_user, pcr_listing_data):
    client.force_authenticate(user=admin_user)

    response = client.get(url, {"limit": 1, "offset": 0})

    assert response.status_code == 200
    assert response.data["count"] == 2
    assert len(response.data["results"]) == 1


def test_pcr_project_list_permissions(client, url, user, admin_user, pcr_listing_data):
    response = client.get(url)
    assert response.status_code == 403

    client.force_authenticate(user=user)
    response = client.get(url)
    assert response.status_code == 403

    client.force_authenticate(user=admin_user)
    response = client.get(url)
    assert response.status_code == 200


def test_pcr_project_create(
    client,
    url,
    admin_user,
    decision,
    agency,
    new_agency,
    test_file1,
    test_file2,
    project_approved_status,
):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project, submission_status=project_approved_status
    )
    substance_from = SubstanceFactory.create()
    substance_to = SubstanceFactory.create()
    client.force_authenticate(user=admin_user)
    delay_cluster1 = PCRDelayClusterFactory()
    delay_cluster2 = PCRDelayClusterFactory()
    root_delay1 = PCRRootCausesOfDelayFactory()
    root_delay2 = PCRRootCausesOfDelayFactory()
    lesson1 = PCRLearnedLessonCategoryFactory(obsolete=False)
    lesson2 = PCRLearnedLessonCategoryFactory(obsolete=False)
    goal1 = PCRGoalFactory()
    goal2 = PCRGoalFactory()
    goal3 = PCRGoalFactory()

    f1 = SimpleUploadedFile(
        "doc1.pdf", b"file1-content", content_type="application/pdf"
    )
    f2 = SimpleUploadedFile(
        "doc2.pdf", b"file2-content", content_type="application/pdf"
    )
    section1 = PCRSupportingEvidenceSectionFactory()
    section2 = PCRSupportingEvidenceSectionFactory()
    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "submission_date": "2026-07-10",
                    "project_date_approved": "2026-07-20",
                    "project_date_completion": "2026-07-21",
                    "phase_out_ods_approved": Decimal(10),
                    "phase_out_ods_actual": Decimal(2),
                    "phase_out_co2_eq_t_approved": Decimal(5),
                    "phase_out_co2_eq_t_actual": Decimal(14),
                    "decision_ids": [decision.id],
                    "financial_figures_status": PCR.FinancialFiguresStatus.FINAL,
                    "financial_figures_status_explanation": "test financial figures explanation 1",
                    "project_goal_achieved": PCR.ProjectGoalAchieved.YES,
                    "project_goal_achieved_explanation": "Project goal achieved explanation 1",
                    "rating": PCR.Rating.SATISFACTORY_PLANNED,
                    "rating_explanation": "Rating explanation 1",
                    "completed_by": PCR.CompletedBy.LEAD_AGENCY,
                    "addresses": "Test project address",
                    "overall_assessment_highlights": [
                        {
                            "agency_id": agency.id,
                            "activity_title": "Activity title 1",
                            "planned_output": "Planned output 1",
                            "actual_activity_output": "Actual activity output 1",
                            "additional_remarks": "Additional remarks 1",
                        },
                        {
                            "agency_id": new_agency.id,
                            "activity_title": "Activity title 2",
                            "planned_output": "Planned output 2",
                            "actual_activity_output": "Actual activity output 2",
                            "additional_remarks": "Additional remarks 2",
                        },
                    ],
                    "additional_comments": [
                        {"entity": "Cooperating agency", "comment": "Comment 1"},
                        {"entity": "Consultants", "comment": "Comment 2"},
                    ],
                    "delay_causes": [
                        {
                            "agency_id": agency.id,
                            "delay_cluster_id": delay_cluster1.id,
                            "root_causes_of_delay": [
                                {
                                    "root_cause_id": root_delay1.id,
                                    "description_roots_causes_of_delay": "description 1",
                                    "action_taken": "text 1",
                                },
                                {
                                    "root_cause_id": root_delay2.id,
                                    "description_roots_causes_of_delay": "description 2",
                                    "action_taken": "text 2",
                                },
                            ],
                        },
                        {
                            "agency_id": new_agency.id,
                            "delay_cluster_id": delay_cluster2.id,
                            "root_causes_of_delay": [
                                {
                                    "root_cause_id": root_delay2.id,
                                    "description_roots_causes_of_delay": "description 3",
                                    "action_taken": "text 3",
                                },
                            ],
                        },
                    ],
                    "learned_lessons": [
                        {
                            "agency_id": agency.id,
                            "lessons": [
                                {
                                    "lesson_id": lesson1.id,
                                    "description": "Description 1",
                                }
                            ],
                        },
                        {
                            "agency_id": new_agency.id,
                            "lessons": [
                                {
                                    "lesson_id": lesson2.id,
                                    "description": "Description 2",
                                }
                            ],
                        },
                    ],
                    "gender_mainstreamings": [
                        {
                            "agency_id": agency.id,
                            "project_preparation": "Project preparation",
                            "prefilled": "Not applicable",
                            "qualitative_description": "Description 1",
                        },
                    ],
                    "sustainable_development_goals": [
                        {
                            "agency_id": new_agency.id,
                            "goals": [
                                {"goal_id": goal1.id, "description": "Description 1"},
                                {"goal_id": goal2.id, "description": "Description 2"},
                            ],
                        },
                        {
                            "agency_id": agency.id,
                            "goals": [
                                {"goal_id": goal3.id, "description": "Description 3"},
                            ],
                        },
                    ],
                    "pcr_projects": [
                        _pcr_project_payload(
                            project,
                            funds_disbursed="12345.67",
                            actual_date_of_completion="2026-06-30",
                            alternative_technologies=[
                                {
                                    "substance_from": substance_from.id,
                                    "substance_to": substance_to.id,
                                }
                            ],
                            enterprises=[
                                {
                                    "name": "Enterprise A",
                                    "address": "Test project address",
                                }
                            ],
                            equipments=[
                                {
                                    "name": "Equipment A",
                                    "description": "Rendered unusable",
                                    "disposal_type": 1,
                                    "disposal_date": "2026-05-31",
                                }
                            ],
                        )
                    ],
                    "supporting_evidences": [
                        {
                            "agency_id": agency.id,
                            "section_id": section1.id,
                            "filename": "doc1.pdf",
                        },
                        {
                            "agency_id": new_agency.id,
                            "section_id": section2.id,
                            "filename": "doc2.pdf",
                        },
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [f1, f2],
        },
        format="multipart",
    )
    assert response.status_code == 201
    pcr = PCR.objects.get(id=response.data["id"])
    pcr_project = PCRProject.objects.get(pcr=pcr, project=project)
    assert response.data["decision_ids"] == [decision.id]
    assert {
        (evidence["agency_id"], evidence["section_id"], evidence["filename"])
        for evidence in response.data["supporting_evidences"]
    } == {
        (agency.id, section1.id, "doc1.pdf"),
        (new_agency.id, section2.id, "doc2.pdf"),
    }
    # submission_date is filled by the server on submit
    assert pcr.submission_date is None
    assert pcr.financial_figures_status == PCR.FinancialFiguresStatus.FINAL
    assert pcr.project_goal_achieved == PCR.ProjectGoalAchieved.YES
    assert pcr.rating == PCR.Rating.SATISFACTORY_PLANNED
    assert pcr.completed_by == PCR.CompletedBy.LEAD_AGENCY
    assert pcr.addresses == "Test project address"

    assert PCRSupportingEvidence.objects.filter(pcr=pcr).count() == 2
    filenames = {se.filename for se in PCRSupportingEvidence.objects.filter(pcr=pcr)}
    assert filenames == {"doc1.pdf", "doc2.pdf"}

    assert pcr_project.funds_disbursed == Decimal("12345.670000000000000")
    assert str(pcr_project.actual_date_of_completion) == "2026-06-30"
    assert list(
        pcr_project.alternative_technologies.values(
            "substance_from_id", "substance_to_id"
        )
    ) == [{"substance_from_id": substance_from.id, "substance_to_id": substance_to.id}]
    assert list(pcr_project.enterprises.values("name", "address")) == [
        {"name": "Enterprise A", "address": "Test project address"}
    ]
    assert list(
        pcr_project.equipments.values(
            "name", "description", "disposal_type", "disposal_date"
        )
    ) == [
        {
            "name": "Equipment A",
            "description": "Rendered unusable",
            "disposal_type": 1,
            "disposal_date": datetime(2026, 5, 31).date(),
        }
    ]

    assert len(pcr.overall_assessment_highlights.all()) == 2
    assert len(pcr.additional_comments.all()) == 2
    assert len(pcr.delay_causes.all()) == 2
    assert len(pcr.learned_lessons.all()) == 2
    assert len(pcr.gender_mainstreamings.all()) == 1
    assert len(pcr.sustainable_development_goals.all()) == 2

    assert response.data["id"] == pcr.id
    assert response.data["meta_project_id"] == meta_project.id
    assert response.data["submission_date"] is None
    assert response.data["project_date_approved"] == "2026-07-20"
    assert response.data["project_date_completion"] == "2026-07-21"
    # computed from the projects (no data here), the sent values are ignored
    assert response.data["phase_out_ods_approved"] is None
    assert response.data["phase_out_ods_actual"] is None
    assert response.data["phase_out_co2_eq_t_approved"] is None
    assert response.data["phase_out_co2_eq_t_actual"] is None
    assert response.data["addresses"] == "Test project address"
    assert response.data["decisions"][0]["id"] == decision.id

    # activities
    assert len(response.data["overall_assessment_highlights"]) == 2
    assert response.data["overall_assessment_highlights"][0]["agency_id"] == agency.id
    assert (
        response.data["overall_assessment_highlights"][1]["agency_id"] == new_agency.id
    )

    # additional comments
    assert len(response.data["additional_comments"]) == 2
    assert response.data["additional_comments"][0]["entity"] == "Cooperating agency"
    assert response.data["additional_comments"][0]["comment"] == "Comment 1"
    assert response.data["additional_comments"][1]["entity"] == "Consultants"
    assert response.data["additional_comments"][1]["comment"] == "Comment 2"

    # delay causes
    assert len(response.data["delay_causes"]) == 2
    assert response.data["delay_causes"][0]["agency_id"] == agency.id
    assert response.data["delay_causes"][0]["delay_cluster"]["id"] == delay_cluster1.id
    root_causes = response.data["delay_causes"][0]["root_causes_of_delay"]
    assert root_causes[0]["root_cause_id"] == root_delay1.id
    assert root_causes[0]["description_roots_causes_of_delay"] == "description 1"
    assert root_causes[0]["action_taken"] == "text 1"
    assert root_causes[1]["root_cause_id"] == root_delay2.id
    assert root_causes[1]["description_roots_causes_of_delay"] == "description 2"
    assert root_causes[1]["action_taken"] == "text 2"

    assert response.data["delay_causes"][1]["agency_id"] == new_agency.id
    assert response.data["delay_causes"][1]["delay_cluster"]["id"] == delay_cluster2.id
    root_causes = response.data["delay_causes"][1]["root_causes_of_delay"]
    assert root_causes[0]["root_cause_id"] == root_delay2.id
    assert root_causes[0]["description_roots_causes_of_delay"] == "description 3"
    assert root_causes[0]["action_taken"] == "text 3"

    # lessons learned
    assert len(response.data["learned_lessons"]) == 2
    assert response.data["learned_lessons"][0]["agency_id"] == agency.id
    lessons = response.data["learned_lessons"][0]["lessons"]
    assert lessons[0]["lesson_id"] == lesson1.id
    assert lessons[0]["description"] == "Description 1"

    assert response.data["learned_lessons"][1]["agency_id"] == new_agency.id
    lessons = response.data["learned_lessons"][1]["lessons"]
    assert lessons[0]["lesson_id"] == lesson2.id
    assert lessons[0]["description"] == "Description 2"

    # gender mainstreamings
    assert len(response.data["gender_mainstreamings"]) == 1
    assert response.data["gender_mainstreamings"][0]["agency_id"] == agency.id
    assert (
        response.data["gender_mainstreamings"][0]["project_preparation"]
        == "Project preparation"
    )
    assert response.data["gender_mainstreamings"][0]["prefilled"] == "Not applicable"
    assert (
        response.data["gender_mainstreamings"][0]["qualitative_description"]
        == "Description 1"
    )

    # sustainable_development_goals
    assert len(response.data["sustainable_development_goals"]) == 2
    assert (
        response.data["sustainable_development_goals"][0]["agency_id"] == new_agency.id
    )
    assert len(response.data["sustainable_development_goals"][0]["goals"]) == 2
    assert (
        response.data["sustainable_development_goals"][0]["goals"][0]["goal_id"]
        == goal1.id
    )
    assert (
        response.data["sustainable_development_goals"][0]["goals"][0]["description"]
        == "Description 1"
    )
    assert (
        response.data["sustainable_development_goals"][0]["goals"][1]["goal_id"]
        == goal2.id
    )
    assert (
        response.data["sustainable_development_goals"][0]["goals"][1]["description"]
        == "Description 2"
    )

    assert response.data["sustainable_development_goals"][1]["agency_id"] == agency.id
    assert len(response.data["sustainable_development_goals"][1]["goals"]) == 1
    assert (
        response.data["sustainable_development_goals"][1]["goals"][0]["goal_id"]
        == goal3.id
    )
    assert (
        response.data["sustainable_development_goals"][1]["goals"][0]["description"]
        == "Description 3"
    )

    assert response.data["pcr_projects"][0]["id"] == pcr_project.id
    assert response.data["pcr_projects"][0]["project_id"] == project.id
    assert response.data["pcr_projects"][0]["funds_disbursed"] == (
        "12345.670000000000000"
    )
    assert response.data["pcr_projects"][0]["actual_date_of_completion"] == (
        "2026-06-30"
    )
    assert response.data["pcr_projects"][0]["alternative_technologies"] == [
        {"substance_from": substance_from.id, "substance_to": substance_to.id}
    ]
    assert response.data["pcr_projects"][0]["enterprises"] == [
        {"name": "Enterprise A", "address": "Test project address"}
    ]
    assert response.data["pcr_projects"][0]["equipments"] == [
        {
            "name": "Equipment A",
            "description": "Rendered unusable",
            "disposal_type": 1,
            "disposal_date": "2026-05-31",
        }
    ]


def test_pcr_project_create_with_multiple_projects(
    client, url, admin_user, project_approved_status
):
    meta_project = MetaProjectFactory.create()
    projects = ProjectFactory.create_batch(
        2, meta_project=meta_project, submission_status=project_approved_status
    )
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "financial_figures_status": PCR.FinancialFiguresStatus.FINAL,
                    "project_goal_achieved": PCR.ProjectGoalAchieved.YES,
                    "rating": PCR.Rating.SATISFACTORY_PLANNED,
                    "completed_by": PCR.CompletedBy.LEAD_AGENCY,
                    "addresses": "First project",
                    "pcr_projects": [
                        _pcr_project_payload(
                            projects[0],
                            actual_date_of_completion="2026-06-30",
                        )
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )
    assert response.status_code == 201
    assert [item["project_id"] for item in response.data["pcr_projects"]] == [
        project.id for project in projects
    ]
    assert PCRProject.objects.filter(pcr_id=response.data["id"]).count() == 2
    assert (
        str(PCRProject.objects.get(project=projects[0]).actual_date_of_completion)
        == "2026-06-30"
    )
    assert PCRProject.objects.get(project=projects[1]).actual_date_of_completion is None


def test_pcr_project_create_includes_approved_and_pending_projects(
    client,
    url,
    admin_user,
    project_approved_status,
    project_draft_status,
    project_submitted_status,
    project_not_approved_status,
):
    meta_project = MetaProjectFactory.create()
    approved_project = ProjectFactory.create(
        meta_project=meta_project, submission_status=project_approved_status
    )
    # pending approval, included, but the PCR can't be submitted until approved
    submitted_project = ProjectFactory.create(
        meta_project=meta_project, submission_status=project_submitted_status
    )
    draft_project = ProjectFactory.create(
        meta_project=meta_project, submission_status=project_draft_status
    )
    ProjectFactory.create(
        meta_project=meta_project, submission_status=project_not_approved_status
    )
    client.force_authenticate(user=admin_user)

    def _post(pcr_projects):
        return client.post(
            url,
            {
                "metadata": json.dumps(
                    {"meta_project_id": meta_project.id, "pcr_projects": pcr_projects},
                    cls=DjangoJSONEncoder,
                ),
                "files": [],
            },
            format="multipart",
        )

    response = _post([_pcr_project_payload(draft_project)])
    assert response.status_code == 400
    assert PCR.objects.count() == 0

    response = _post([])
    assert response.status_code == 201
    assert [
        (item["project_id"], item["project_submission_status"])
        for item in response.data["pcr_projects"]
    ] == [(approved_project.id, "Approved"), (submitted_project.id, "Submitted")]
    assert not PCRProject.objects.filter(project=draft_project).exists()


def test_pcr_project_create_rejects_nonexistent_meta_project(client, url, admin_user):
    nonexistent_meta_project_id = 999999
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {"meta_project_id": nonexistent_meta_project_id}, cls=DjangoJSONEncoder
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["meta_project_id"] == [
        f'Invalid pk "{nonexistent_meta_project_id}" - object does not exist.'
    ]
    assert PCR.objects.count() == 0


def test_pcr_project_create_rejects_nonexistent_nested_project(client, url, admin_user):
    meta_project = MetaProjectFactory.create()
    nonexistent_project_id = 999999
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "pcr_projects": [{"project_id": nonexistent_project_id}],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["pcr_projects"][0]["project_id"] == [
        f'Invalid pk "{nonexistent_project_id}" - object does not exist.'
    ]
    assert PCR.objects.count() == 0


def test_pcr_project_create_rejects_unrelated_nested_project(client, url, admin_user):
    meta_project = MetaProjectFactory.create()
    unrelated_project = ProjectFactory.create(meta_project=MetaProjectFactory.create())
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "pcr_projects": [{"project_id": unrelated_project.id}],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["pcr_projects"] == [
        "Projects do not belong to this PCR's MetaProject: " f"{unrelated_project.id}."
    ]
    assert PCR.objects.count() == 0


def test_pcr_project_create_rejects_duplicate_nested_projects(client, url, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(meta_project=meta_project)
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "pcr_projects": [
                        {"project_id": project.id},
                        {"project_id": project.id},
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["pcr_projects"] == [
        f"Duplicate Project IDs are not allowed: {project.id}."
    ]
    assert PCR.objects.count() == 0


def test_pcr_project_create_rejects_project_already_assigned_to_pcr(
    client, url, admin_user, project_approved_status
):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project, submission_status=project_approved_status
    )
    existing_pcr = PCR.objects.create(meta_project=meta_project)
    PCRProject.objects.create(pcr=existing_pcr, project=project)
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["meta_project_id"] == [
        f"MetaProject has Projects already assigned to a PCR: {project.id}."
    ]
    assert PCR.objects.count() == 1
    assert PCRProject.objects.count() == 1


def test_pcr_project_create_rolls_back_when_nested_creation_fails(
    client, url, admin_user, project_approved_status
):
    meta_project = MetaProjectFactory.create()
    ProjectFactory.create_batch(
        2, meta_project=meta_project, submission_status=project_approved_status
    )
    client.force_authenticate(user=admin_user)
    actual_create = PCRProject.objects.create
    call_count = 0

    def create_then_fail(**kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise serializers.ValidationError("Nested creation failed.")
        return actual_create(**kwargs)

    with patch.object(PCRProject.objects, "create", side_effect=create_then_fail):
        response = client.post(
            url,
            {
                "metadata": json.dumps(
                    {
                        "meta_project_id": meta_project.id,
                    },
                    cls=DjangoJSONEncoder,
                ),
                "files": [],
            },
            format="multipart",
        )

    assert response.status_code == 400
    assert PCR.objects.count() == 0
    assert PCRProject.objects.count() == 0


def test_pcr_project_create_permissions(client, url, user, admin_user):
    meta_project = MetaProjectFactory.create()
    ProjectFactory.create(meta_project=meta_project)
    payload = {
        "metadata": json.dumps(
            {
                "meta_project_id": meta_project.id,
            },
            cls=DjangoJSONEncoder,
        ),
        "files": [],
    }
    response = client.post(url, payload, format="multipart")
    assert response.status_code == 403

    client.force_authenticate(user=user)
    response = client.post(url, payload, format="multipart")
    assert response.status_code == 403

    client.force_authenticate(user=admin_user)
    response = client.post(url, payload, format="multipart")
    assert response.status_code == 201


def test_pcr_create_dafaults(client, admin_user, decision, project_approved_status):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project,
        submission_status=project_approved_status,
        post_excom_decision=decision,
        total_number_of_customs_officers_trained=3,
        total_number_of_technicians_trained_actual=4,
        total_number_of_trainers_trained_actual=3,
        version=3.0,
        date_approved=date(2026, 7, 20),
        date_completion=date(2026, 7, 20),
    )
    client.force_authenticate(user=admin_user)
    url = reverse("project-completion-report-create-defaults")
    response = client.get(url, {"meta_project_id": meta_project.id})

    assert response.status_code == 200
    assert response.data["meta_project_id"] == meta_project.id
    assert response.data["country"] == meta_project.country.id
    assert response.data["decisions"] == [decision.id]
    assert response.data["project_date_approved"] == project.date_approved
    assert response.data["project_date_completion"] == project.date_completion
    # no ODS/ODP entries nor APRs (see test_pcr_phase_out.py)
    assert response.data["phase_out_ods_approved"] is None
    assert response.data["phase_out_ods_actual"] is None
    assert response.data["phase_out_co2_eq_t_approved"] is None
    assert response.data["phase_out_co2_eq_t_actual"] is None
    # no project specific fields set up for the project
    assert response.data["impact_indicators"] == []


def test_pcr_create_defaults_receive_pcr(client, admin_user, decision):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project,
        version=3.0,
        total_number_of_customs_officers_trained=5,
        total_number_of_technicians_trained_actual=4,
        total_number_of_trainers_trained_actual=3,
    )
    pcr = PCRFactory(
        meta_project=meta_project,
        project_date_approved=date(2026, 7, 20),
        project_date_completion=date(2026, 7, 20),
        phase_out_ods_approved=Decimal(23),
        phase_out_ods_actual=Decimal(42),
        phase_out_co2_eq_t_approved=Decimal(21),
        phase_out_co2_eq_t_actual=Decimal(12),
    )
    pcr_project = PCRProjectFactory(pcr=pcr, project=project)
    PCRProjectEnterpriseFactory(pcr_project=pcr_project)
    PCRProjectEnterpriseFactory(pcr_project=pcr_project)

    pcr.decisions.add(decision)

    client.force_authenticate(user=admin_user)
    url = reverse("project-completion-report-create-defaults")
    response = client.get(url, {"meta_project_id": meta_project.id, "pcr_id": pcr.id})

    assert response.status_code == 200
    assert response.data["meta_project_id"] == meta_project.id
    assert response.data["country"] == meta_project.country.id
    assert response.data["decisions"] == [
        decision.id for decision in pcr.decisions.all()
    ]
    assert response.data["project_date_approved"] == pcr.project_date_approved
    assert response.data["project_date_completion"] == pcr.project_date_completion
    assert response.data["phase_out_ods_approved"] == pcr.phase_out_ods_approved
    assert response.data["phase_out_ods_actual"] == pcr.phase_out_ods_actual
    assert (
        response.data["phase_out_co2_eq_t_approved"] == pcr.phase_out_co2_eq_t_approved
    )
    assert response.data["phase_out_co2_eq_t_actual"] == pcr.phase_out_co2_eq_t_actual
    assert (
        response.data["phase_out_co2_eq_t_approved"] == pcr.phase_out_co2_eq_t_approved
    )
    assert response.data["phase_out_co2_eq_t_actual"] == pcr.phase_out_co2_eq_t_actual
    assert response.data["impact_indicators"] == []


def test_pcr_retrieve(client, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(meta_project=meta_project)
    pcr = PCR.objects.create(meta_project=meta_project, submission_date="2026-07-10")
    pcr_project = PCRProject.objects.create(
        pcr=pcr,
        project=project,
        funds_disbursed="123.45",
        actual_date_of_completion="2026-06-30",
    )
    substance_from = SubstanceFactory.create()
    substance_to = SubstanceFactory.create()
    pcr_project.alternative_technologies.create(
        substance_from=substance_from,
        substance_to=substance_to,
    )
    pcr_project.enterprises.create(
        name="Retrieve enterprise",
        address="Retrieve address",
    )
    pcr_project.equipments.create(
        name="Retrieve equipment",
        description="Retrieve description",
        disposal_type=1,
        disposal_date="2026-05-31",
    )
    client.force_authenticate(user=admin_user)

    response = client.get(reverse("project-completion-report-detail", args=[pcr.id]))

    assert response.status_code == 200
    assert response.data["id"] == pcr.id
    assert response.data["meta_project_id"] == meta_project.id
    assert response.data["submission_date"] == "2026-07-10"
    assert response.data["pcr_projects"][0]["project_id"] == project.id
    assert response.data["pcr_projects"][0]["funds_disbursed"] == (
        "123.450000000000000"
    )
    assert response.data["pcr_projects"][0]["actual_date_of_completion"] == (
        "2026-06-30"
    )
    assert response.data["pcr_projects"][0]["alternative_technologies"] == [
        {"substance_from": substance_from.id, "substance_to": substance_to.id}
    ]
    assert response.data["pcr_projects"][0]["enterprises"] == [
        {"name": "Retrieve enterprise", "address": "Retrieve address"}
    ]
    assert response.data["pcr_projects"][0]["equipments"] == [
        {
            "name": "Retrieve equipment",
            "description": "Retrieve description",
            "disposal_type": 1,
            "disposal_date": "2026-05-31",
        }
    ]


@pytest.mark.parametrize("method", ["patch", "put"])
def test_pcr_update_ignores_submission_date_and_updates_nested_project(
    client, admin_user, method
):
    meta_project = MetaProjectFactory.create()
    projects = ProjectFactory.create_batch(2, meta_project=meta_project)
    pcr = PCR.objects.create(meta_project=meta_project)
    pcr_projects = [
        PCRProject.objects.create(pcr=pcr, project=project) for project in projects
    ]
    existing_enterprise = PCRProjectEnterprise.objects.create(
        pcr_project=pcr_projects[0],
        name="Existing enterprise",
        address="Existing address",
    )
    substance_from = SubstanceFactory.create()
    substance_to = SubstanceFactory.create()
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])
    client.force_authenticate(user=admin_user)

    response = getattr(client, method)(
        detail_url,
        {
            "metadata": json.dumps(
                {
                    "submission_date": "2026-07-10",
                    "financial_figures_status": PCR.FinancialFiguresStatus.FINAL,
                    "project_goal_achieved": PCR.ProjectGoalAchieved.YES,
                    "rating": PCR.Rating.SATISFACTORY_PLANNED,
                    "completed_by": PCR.CompletedBy.LEAD_AGENCY,
                    "addresses": "Updated address",
                    "pcr_projects": [
                        _pcr_project_payload(
                            projects[0],
                            funds_disbursed="9876.54",
                            actual_date_of_completion="2026-08-31",
                            alternative_technologies=[
                                {
                                    "substance_from": substance_from.id,
                                    "substance_to": substance_to.id,
                                }
                            ],
                            enterprises=[
                                {
                                    "name": "Updated enterprise",
                                    "address": "Updated address",
                                }
                            ],
                            equipments=[
                                {
                                    "name": "Updated equipment",
                                    "description": "Disposed",
                                    "disposal_type": 2,
                                    "disposal_date": "2026-09-30",
                                }
                            ],
                        )
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 200
    pcr.refresh_from_db()
    for pcr_project in pcr_projects:
        pcr_project.refresh_from_db()
    # submission_date is filled by the server on submit
    assert pcr.submission_date is None
    assert pcr_projects[0].funds_disbursed == Decimal("9876.540000000000000")
    assert str(pcr_projects[0].actual_date_of_completion) == "2026-08-31"
    assert not PCRProjectEnterprise.objects.filter(id=existing_enterprise.id).exists()
    assert list(
        pcr_projects[0].alternative_technologies.values(
            "substance_from_id", "substance_to_id"
        )
    ) == [{"substance_from_id": substance_from.id, "substance_to_id": substance_to.id}]
    assert list(
        pcr_projects[0].equipments.values(
            "name", "description", "disposal_type", "disposal_date"
        )
    ) == [
        {
            "name": "Updated equipment",
            "description": "Disposed",
            "disposal_type": 2,
            "disposal_date": datetime(2026, 9, 30).date(),
        }
    ]
    assert pcr_projects[1].alternative_technologies.count() == 0
    assert response.data["id"] == pcr.id
    assert response.data["submission_date"] is None
    assert response.data["addresses"] == "Updated address"
    assert response.data["pcr_projects"][0]["funds_disbursed"] == (
        "9876.540000000000000"
    )


def test_pcr_update_rejects_unrelated_nested_project(client, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(meta_project=meta_project)
    unrelated_project = ProjectFactory.create(meta_project=MetaProjectFactory.create())
    pcr = PCR.objects.create(meta_project=meta_project)
    PCRProject.objects.create(pcr=pcr, project=project)
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])
    client.force_authenticate(user=admin_user)

    response = client.patch(
        detail_url,
        {
            "metadata": json.dumps(
                {"pcr_projects": [{"project_id": unrelated_project.id}]},
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert response.data["pcr_projects"] == [
        "Projects do not belong to this PCR's MetaProject: " f"{unrelated_project.id}."
    ]


def test_pcr_update_rolls_back_parent_and_nested_projects(client, admin_user):
    meta_project = MetaProjectFactory.create()
    projects = ProjectFactory.create_batch(2, meta_project=meta_project)
    pcr = PCR.objects.create(meta_project=meta_project)
    pcr_projects = [
        PCRProject.objects.create(pcr=pcr, project=project) for project in projects
    ]
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])
    client.force_authenticate(user=admin_user)
    actual_save = PCRProject.save
    call_count = 0

    def save_then_fail(instance, *args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise serializers.ValidationError("Nested update failed.")
        return actual_save(instance, *args, **kwargs)

    with patch.object(PCRProject, "save", new=save_then_fail):
        response = client.patch(
            detail_url,
            {
                "metadata": json.dumps(
                    {
                        "submission_date": "2026-07-10",
                        "pcr_projects": [
                            {
                                "project_id": project.id,
                                "actual_date_of_completion": "2026-07-10",
                            }
                            for project in projects
                        ],
                    },
                    cls=DjangoJSONEncoder,
                ),
                "files": [],
            },
            format="multipart",
        )

    assert response.status_code == 400
    pcr.refresh_from_db()
    for pcr_project in pcr_projects:
        pcr_project.refresh_from_db()
    assert pcr.submission_date is None
    assert [pcr_project.actual_date_of_completion for pcr_project in pcr_projects] == [
        None,
        None,
    ]


def test_pcr_update_nonexistent_pcr(client, admin_user):
    client.force_authenticate(user=admin_user)
    detail_url = reverse("project-completion-report-detail", args=[999999])

    response = client.patch(
        detail_url,
        {
            "metadata": json.dumps(
                {"submission_date": "2026-07-10"}, cls=DjangoJSONEncoder
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 404


def test_pcr_update_permissions(client, user, admin_user):
    meta_project = MetaProjectFactory.create()
    pcr = PCR.objects.create(meta_project=meta_project)
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])
    payload = {
        "metadata": json.dumps(
            {"submission_date": "2026-07-10"}, cls=DjangoJSONEncoder
        ),
        "files": [],
    }

    response = client.patch(detail_url, payload, format="multipart")
    assert response.status_code == 403

    client.force_authenticate(user=user)
    response = client.patch(detail_url, payload, format="multipart")
    assert response.status_code == 403

    client.force_authenticate(user=admin_user)
    response = client.patch(detail_url, payload, format="multipart")
    assert response.status_code == 200


def test_pcr_project_filters(client, url, admin_user, pcr_listing_data):
    client.force_authenticate(user=admin_user)
    filter_cases = [
        ("region_id", pcr_listing_data["region_a"].id),
        ("country_id", pcr_listing_data["country_a"].id),
        ("lead_agency_id", pcr_listing_data["lead_agency_a"].id),
        ("cooperating_agency_id", pcr_listing_data["coop_agency_a"].id),
        ("cluster_id", pcr_listing_data["cluster_a"].id),
        ("project_type_id", pcr_listing_data["type_a"].id),
        ("sector_id", pcr_listing_data["sector_a"].id),
        ("subsector_id", pcr_listing_data["subsector_a"].id),
        ("category", Project.Category.IND),
        ("pcr_due", "true"),
    ]

    for param, value in filter_cases:
        response = client.get(url, {param: value})
        assert response.status_code == 200, param
        assert [row["project_metacode"] for row in _results(response)] == [
            "PCR-META-001"
        ], param

    response = client.get(url, {"pcr_due": "false"})
    assert response.status_code == 200
    assert [row["project_metacode"] for row in _results(response)] == ["PCR-META-002"]


def test_pcr_project_search(client, url, admin_user, pcr_listing_data):
    client.force_authenticate(user=admin_user)

    response = client.get(url, {"search": "PCR-META-001"})
    assert response.status_code == 200
    assert [row["project_metacode"] for row in _results(response)] == ["PCR-META-001"]

    response = client.get(url, {"search": "Beta Completion"})
    assert response.status_code == 200
    assert [row["project_metacode"] for row in _results(response)] == ["PCR-META-002"]


def test_pcr_project_submission_date_range(client, url, admin_user, pcr_listing_data):
    client.force_authenticate(user=admin_user)

    response = client.get(url, {"submission_date_after": "2026-06-01"})
    assert response.status_code == 200
    assert [row["project_metacode"] for row in _results(response)] == ["PCR-META-002"]

    response = client.get(
        url,
        {
            "submission_date_after": "2026-05-01",
            "submission_date_before": "2026-05-31",
        },
    )
    assert response.status_code == 200
    assert [row["project_metacode"] for row in _results(response)] == ["PCR-META-001"]


def test_pcr_project_list_filters_are_scoped_to_pcr_queryset(
    client, admin_user, pcr_listing_data
):
    client.force_authenticate(user=admin_user)
    unused_country = CountryFactory.create(name="PCR Country Without PCR")
    ProjectFactory.create(country=unused_country, metacode="PCR-META-UNUSED")

    response = client.get(reverse("project-completion-report-list-filters"))

    assert response.status_code == 200
    assert {country["name"] for country in response.data["country"]} == {
        "PCR Country A",
        "PCR Country B",
    }
    assert "PCR Country Without PCR" not in {
        country["name"] for country in response.data["country"]
    }
    assert response.data["region"] == [
        {"id": pcr_listing_data["region_a"].id, "name": "PCR Region A"},
        {"id": pcr_listing_data["project_b"].country.parent_id, "name": "PCR Region B"},
    ]
    assert response.data["cooperating_agency"] == [
        {"id": pcr_listing_data["coop_agency_a"].id, "name": "PCR Coop Agency A"}
    ]
    assert {option["name"] for option in response.data["pcr_due"]} == {"Yes", "No"}


@pytest.mark.parametrize("prefilled", [True, "Maybe"])
def test_pcr_update_rejects_invalid_gender_mainstreaming_prefilled(
    client, admin_user, prefilled
):
    meta_project = MetaProjectFactory.create()
    pcr = PCR.objects.create(meta_project=meta_project)
    agency = AgencyFactory.create()
    client.force_authenticate(user=admin_user)

    response = client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {
                    "gender_mainstreamings": [
                        {
                            "agency_id": agency.id,
                            "project_preparation": "Project preparation",
                            "prefilled": prefilled,
                            "qualitative_description": "Description",
                        },
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 400
    assert "prefilled" in str(response.data)
    assert not pcr.gender_mainstreamings.exists()


@pytest.mark.parametrize("empty_value", [None, ""])
def test_pcr_update_allows_incomplete_gender_mainstreaming(
    client, admin_user, empty_value
):
    # prefilled and qualitative_description are only required on submit/approve
    pcr = PCR.objects.create(meta_project=MetaProjectFactory.create())
    agency = AgencyFactory.create()
    client.force_authenticate(user=admin_user)

    response = client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {
                    "gender_mainstreamings": [
                        {
                            "agency_id": agency.id,
                            "project_preparation": "Project preparation",
                            "prefilled": empty_value,
                            "qualitative_description": empty_value,
                        },
                    ],
                },
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 200
    gender_mainstreaming = pcr.gender_mainstreamings.get()
    assert gender_mainstreaming.prefilled == empty_value
    assert gender_mainstreaming.qualitative_description == empty_value


def _patch_sdgs(client, pcr, sustainable_development_goals):
    return client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {"sustainable_development_goals": sustainable_development_goals},
                cls=DjangoJSONEncoder,
            ),
            "files": [],
        },
        format="multipart",
    )


def test_pcr_update_sdg_applying(client, admin_user):
    pcr = PCR.objects.create(meta_project=MetaProjectFactory.create())
    agency = AgencyFactory.create()
    other_agency = AgencyFactory.create()
    goal = PCRGoalFactory.create()
    client.force_authenticate(user=admin_user)

    response = _patch_sdgs(
        client,
        pcr,
        [
            {
                "agency_id": agency.id,
                "sdg_applying": False,
                "sdg_not_applying_explanation": "Not relevant for this project",
            },
            {
                "agency_id": other_agency.id,
                "sdg_applying": True,
                # dropped, as it only applies when the project did not contribute
                "sdg_not_applying_explanation": "Stale explanation",
                "goals": [{"goal_id": goal.id, "description": "Contribution"}],
            },
        ],
    )

    assert response.status_code == 200
    sdgs = {sdg.agency_id: sdg for sdg in pcr.sustainable_development_goals.all()}
    assert sdgs[agency.id].sdg_applying is False
    assert (
        sdgs[agency.id].sdg_not_applying_explanation == "Not relevant for this project"
    )
    assert not sdgs[agency.id].goals.exists()
    assert sdgs[other_agency.id].sdg_applying is True
    assert sdgs[other_agency.id].sdg_not_applying_explanation is None
    assert list(sdgs[other_agency.id].goals.all()) == [goal]

    response = client.get(reverse("project-completion-report-detail", args=[pcr.id]))
    returned = {
        sdg["agency_id"]: sdg for sdg in response.data["sustainable_development_goals"]
    }
    assert returned[agency.id]["sdg_applying"] is False
    assert (
        returned[agency.id]["sdg_not_applying_explanation"]
        == "Not relevant for this project"
    )
    assert returned[other_agency.id]["sdg_applying"] is True


@pytest.mark.parametrize("explanation", [None, "  "])
def test_pcr_update_allows_sdg_not_applying_without_explanation(
    client, admin_user, explanation
):
    # The explanation is only required on submit/approve
    pcr = PCR.objects.create(meta_project=MetaProjectFactory.create())
    agency = AgencyFactory.create()
    client.force_authenticate(user=admin_user)

    response = _patch_sdgs(
        client,
        pcr,
        [
            {
                "agency_id": agency.id,
                "sdg_applying": False,
                "sdg_not_applying_explanation": explanation,
            }
        ],
    )

    assert response.status_code == 200
    assert pcr.sustainable_development_goals.get().sdg_applying is False


def test_pcr_update_rejects_goals_if_sdg_not_applying(client, admin_user):
    pcr = PCR.objects.create(meta_project=MetaProjectFactory.create())
    agency = AgencyFactory.create()
    goal = PCRGoalFactory.create()
    client.force_authenticate(user=admin_user)

    response = _patch_sdgs(
        client,
        pcr,
        [
            {
                "agency_id": agency.id,
                "sdg_applying": False,
                "sdg_not_applying_explanation": "Explanation",
                "goals": [{"goal_id": goal.id, "description": "Contribution"}],
            }
        ],
    )

    assert response.status_code == 400
    assert "goals" in str(response.data)
    assert not pcr.sustainable_development_goals.exists()


def test_increase_version_copies_sdg_applying(admin_user):
    pcr = PCR.objects.create(meta_project=MetaProjectFactory.create())
    PCRSustainableDevelopmentGoal.objects.create(
        pcr=pcr,
        agency=AgencyFactory.create(),
        sdg_applying=False,
        sdg_not_applying_explanation="Not relevant",
    )

    pcr.increase_version(admin_user)

    archived = PCR.objects.really_all().get(latest_pcr=pcr)
    archived_sdg = archived.sustainable_development_goals.get()
    assert archived_sdg.sdg_applying is False
    assert archived_sdg.sdg_not_applying_explanation == "Not relevant"


def test_pcr_update_completed_by_date_and_not_applicable_rows(client, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(meta_project=meta_project)
    pcr = PCR.objects.create(meta_project=meta_project)
    pcr_project = PCRProject.objects.create(pcr=pcr, project=project)
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])
    client.force_authenticate(user=admin_user)

    response = client.patch(
        detail_url,
        {
            "metadata": json.dumps(
                {
                    "completed_by": PCR.CompletedBy.LEAD_AGENCY,
                    "completed_by_date": "2026-12-01",
                    "pcr_projects": [
                        _pcr_project_payload(
                            project,
                            alternative_technologies_not_applicable=True,
                            enterprises_not_applicable=True,
                            equipments_not_applicable=False,
                        )
                    ],
                }
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 200, response.data
    pcr.refresh_from_db()
    pcr_project.refresh_from_db()
    assert str(pcr.completed_by_date) == "2026-12-01"
    assert pcr_project.alternative_technologies_not_applicable is True
    assert pcr_project.enterprises_not_applicable is True
    assert pcr_project.equipments_not_applicable is False

    response = client.get(detail_url)
    assert response.data["completed_by_date"] == "2026-12-01"
    project_data = response.data["pcr_projects"][0]
    assert project_data["alternative_technologies_not_applicable"] is True
    assert project_data["enterprises_not_applicable"] is True
    assert project_data["equipments_not_applicable"] is False

    # the archived version keeps the values
    pcr.increase_version(admin_user)
    archived = PCR.objects.really_all().get(latest_pcr=pcr)
    assert str(archived.completed_by_date) == "2026-12-01"
    assert archived.pcr_projects.get().enterprises_not_applicable is True


def _endorsed_apr(project, year, date_actual_completion, endorsed=True):
    # there is a single progress report per year
    progress_report = AnnualProgressReport.objects.filter(year=year).first()
    if not progress_report:
        progress_report = AnnualProgressReportFactory(year=year, endorsed=endorsed)
    agency_report = AnnualAgencyProjectReportFactory(progress_report=progress_report)
    return AnnualProjectReportFactory(
        project=project,
        report=agency_report,
        date_actual_completion=date_actual_completion,
    )


def test_pcr_create_prefills_actual_date_of_completion_from_apr(
    client, url, admin_user, project_approved_status
):
    meta_project = MetaProjectFactory.create()
    projects = ProjectFactory.create_batch(
        3,
        meta_project=meta_project,
        submission_status=project_approved_status,
        date_completion=date(2025, 12, 31),
    )
    # the latest endorsed APR is used
    _endorsed_apr(projects[0], 2024, date(2024, 5, 31))
    _endorsed_apr(projects[0], 2025, date(2025, 6, 30))
    _endorsed_apr(projects[0], 2026, date(2026, 7, 31), endorsed=False)
    # the value sent by the user is kept
    _endorsed_apr(projects[1], 2025, date(2025, 6, 30))
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    "pcr_projects": [
                        _pcr_project_payload(
                            projects[1],
                            actual_date_of_completion="2026-01-15",
                            # derived from the project, can't be changed
                            planned_date_of_completion="2030-01-01",
                        )
                    ],
                }
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 201, response.data
    data = {item["project_id"]: item for item in response.data["pcr_projects"]}
    assert data[projects[0].id]["actual_date_of_completion"] == "2025-06-30"
    assert data[projects[1].id]["actual_date_of_completion"] == "2026-01-15"
    # no endorsed APR
    assert data[projects[2].id]["actual_date_of_completion"] is None
    for project in projects:
        assert data[project.id]["planned_date_of_completion"] == "2025-12-31"
    assert not PCRProject.objects.filter(
        planned_date_of_completion__isnull=False
    ).exists()


def test_pcr_update_planned_date_of_completion_is_read_only(client, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(
        meta_project=meta_project, date_completion=date(2025, 12, 31)
    )
    pcr = PCR.objects.create(meta_project=meta_project)
    pcr_project = PCRProject.objects.create(
        pcr=pcr, project=project, actual_date_of_completion=date(2025, 6, 30)
    )
    client.force_authenticate(user=admin_user)

    response = client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {
                    "pcr_projects": [
                        _pcr_project_payload(
                            project,
                            planned_date_of_completion="2030-01-01",
                            actual_date_of_completion="2026-02-28",
                        )
                    ]
                }
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 200, response.data
    pcr_project.refresh_from_db()
    assert pcr_project.planned_date_of_completion is None
    assert str(pcr_project.actual_date_of_completion) == "2026-02-28"
    project_data = response.data["pcr_projects"][0]
    assert project_data["planned_date_of_completion"] == "2025-12-31"
    assert project_data["actual_date_of_completion"] == "2026-02-28"


def _mya_with_projects(project_approved_status, count=2):
    meta_project = MetaProjectFactory.create(type=MetaProject.MetaProjectType.MYA)
    projects = ProjectFactory.create_batch(
        count,
        meta_project=meta_project,
        submission_status=project_approved_status,
        date_completion=date(2025, 12, 31),
    )
    return meta_project, projects


def test_pcr_create_mya_date_completion_is_latest_project_date(
    client, url, admin_user, project_approved_status
):
    meta_project, projects = _mya_with_projects(project_approved_status)
    _endorsed_apr(projects[0], 2025, date(2025, 6, 30))
    client.force_authenticate(user=admin_user)

    response = client.post(
        url,
        {
            "metadata": json.dumps(
                {
                    "meta_project_id": meta_project.id,
                    # the value sent is not used for an MYA
                    "project_date_completion": "2020-01-01",
                    "pcr_projects": [
                        _pcr_project_payload(
                            projects[1], actual_date_of_completion="2026-03-15"
                        )
                    ],
                }
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 201, response.data
    assert response.data["project_date_completion"] == "2026-03-15"


def test_pcr_update_mya_date_completion_is_recomputed(
    client, admin_user, project_approved_status
):
    meta_project, projects = _mya_with_projects(project_approved_status)
    pcr = PCR.objects.create(
        meta_project=meta_project, project_date_completion=date(2025, 6, 30)
    )
    PCRProject.objects.create(
        pcr=pcr, project=projects[0], actual_date_of_completion=date(2025, 6, 30)
    )
    PCRProject.objects.create(pcr=pcr, project=projects[1])
    client.force_authenticate(user=admin_user)
    detail_url = reverse("project-completion-report-detail", args=[pcr.id])

    def patch_pcr(payload):
        return client.patch(
            detail_url,
            {"metadata": json.dumps(payload), "files": []},
            format="multipart",
        )

    response = patch_pcr(
        {
            "project_date_completion": "2020-01-01",
            "pcr_projects": [
                _pcr_project_payload(
                    projects[1], actual_date_of_completion="2026-08-31"
                )
            ],
        }
    )
    assert response.status_code == 200, response.data
    assert response.data["project_date_completion"] == "2026-08-31"

    # moving the latest date earlier also changes the date of the project
    response = patch_pcr(
        {
            "pcr_projects": [
                _pcr_project_payload(
                    projects[1], actual_date_of_completion="2025-01-31"
                )
            ],
        }
    )
    assert response.status_code == 200, response.data
    assert response.data["project_date_completion"] == "2025-06-30"
    pcr.refresh_from_db()
    assert str(pcr.project_date_completion) == "2025-06-30"


def test_pcr_update_individual_date_completion_is_not_recomputed(client, admin_user):
    meta_project = MetaProjectFactory.create()
    project = ProjectFactory.create(meta_project=meta_project)
    pcr = PCR.objects.create(
        meta_project=meta_project, project_date_completion=date(2025, 6, 30)
    )
    PCRProject.objects.create(pcr=pcr, project=project)
    client.force_authenticate(user=admin_user)

    response = client.patch(
        reverse("project-completion-report-detail", args=[pcr.id]),
        {
            "metadata": json.dumps(
                {
                    "pcr_projects": [
                        _pcr_project_payload(
                            project, actual_date_of_completion="2026-08-31"
                        )
                    ]
                }
            ),
            "files": [],
        },
        format="multipart",
    )

    assert response.status_code == 200, response.data
    assert response.data["project_date_completion"] == "2025-06-30"


def test_pcr_create_defaults_mya_date_completion(
    client, admin_user, project_approved_status
):
    meta_project, projects = _mya_with_projects(project_approved_status, count=3)
    _endorsed_apr(projects[0], 2025, date(2025, 6, 30))
    _endorsed_apr(projects[1], 2025, date(2026, 2, 28))
    client.force_authenticate(user=admin_user)
    defaults_url = reverse("project-completion-report-create-defaults")

    # new PCR: the latest actual date of completion from the APRs
    response = client.get(defaults_url, {"meta_project_id": meta_project.id})
    assert response.status_code == 200
    assert response.data["project_date_completion"] == date(2026, 2, 28)

    # existing PCR: the latest actual date of completion of its projects
    pcr = PCR.objects.create(
        meta_project=meta_project, project_date_completion=date(2025, 1, 1)
    )
    PCRProject.objects.create(
        pcr=pcr, project=projects[0], actual_date_of_completion=date(2026, 9, 30)
    )
    PCRProject.objects.create(pcr=pcr, project=projects[1])
    response = client.get(
        defaults_url, {"meta_project_id": meta_project.id, "pcr_id": pcr.id}
    )
    assert response.status_code == 200
    assert response.data["project_date_completion"] == date(2026, 9, 30)


def test_pcr_create_defaults_mya_without_dates_keeps_project_date(
    client, admin_user, project_approved_status
):
    meta_project, _ = _mya_with_projects(project_approved_status)
    client.force_authenticate(user=admin_user)

    response = client.get(
        reverse("project-completion-report-create-defaults"),
        {"meta_project_id": meta_project.id},
    )

    assert response.status_code == 200
    assert response.data["project_date_completion"] == date(2025, 12, 31)
