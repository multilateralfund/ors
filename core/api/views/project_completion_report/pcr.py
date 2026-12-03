from typing import cast
import json

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.db.models import Exists, OuterRef, Prefetch, QuerySet
from django_filters.rest_framework import DjangoFilterBackend

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import inline_serializer

from rest_framework import filters, generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework import serializers
import openpyxl

# pylint: disable=broad-exception-caught

from core.models import User
from core.api.filters.project_completion_report import (
    PCRProjectFilter,
    project_has_cooperating_agency_q,
)
from core.api.pcr_impact_indicators import (
    build_impact_indicators,
    represent_impact_indicators,
)
from core.api.pcr_last_tranche import get_last_tranche_error
from core.api.pcr_phase_out import get_pcr_phase_out
from core.api.permissions import (
    DenyAll,
    HasPCRApproveAccess,
    HasPCREditAccess,
    HasPCRRequestAdjustmentsAccess,
    HasPCRSubmitAccess,
    HasPCRViewAccess,
)
from core.api.serializers.project_completion_report import (
    PCRCreateSerializer,
    PCRLearnedLessonCategorySerializer,
    PCRProjectListSerializer,
    PCRDelayClusterSerializer,
    PCRDetailSerializer,
    PCRRootCausesOfDelaySerializer,
    PCRUpdateSerializer,
    PCRVersionSerializer,
)
from core.api.export.project_completion_report import PCRSubmissionLogWriter
from core.api.utils import workbook_response
from core.api.views.project_completion_report.pcr_workflow import PCRWorkflowMixin
from core.api.views.project_completion_report.utils import (
    filter_pcr_permissions,
    filter_pcr_projects_permissions,
    get_latest_meeting_approval_period,
    get_pcr_accessible_meta_projects,
)
from core.api.views.utils import get_country_regions
from core.models.country import Country
from core.models.project import Project
from core.models.project_completion_report import (
    PCR,
    PCRAdditionalComment,
    PCRDelayCause,
    PCRDelayCauseRootCause,
    PCRDelayCluster,
    PCRFutureProjectRecommendation,
    PCRGenderMainstreaming,
    PCRLearnedLesson,
    PCRLearnedLessonCategory,
    PCRLearnedLessonDescription,
    PCROverallAssessmentHighlight,
    PCRProject,
    PCRRootCausesOfDelay,
    PCRSupportingEvidence,
    PCRSustainableDevelopmentGoal,
    PCRSustainableDevelopmentGoalDescription,
)


class PCRDelayClusterListView(generics.ListAPIView):
    permission_classes = [HasPCRViewAccess]
    queryset = PCRDelayCluster.objects.order_by("sort_order", "name")
    serializer_class = PCRDelayClusterSerializer


class PCRRootCausesOfDelayListView(generics.ListAPIView):
    permission_classes = [HasPCRViewAccess]
    queryset = PCRRootCausesOfDelay.objects.order_by("sort_order", "name")
    serializer_class = PCRRootCausesOfDelaySerializer


class PCRLearnedLessonCategoryListView(generics.ListAPIView):
    permission_classes = [HasPCRViewAccess]
    queryset = PCRLearnedLessonCategory.objects.order_by("sort_order", "name")
    serializer_class = PCRLearnedLessonCategorySerializer


class PCRProjectViewSet(
    PCRWorkflowMixin,
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
):
    parser_classes = (MultiPartParser, FormParser)

    serializer_class = PCRProjectListSerializer
    filterset_class = PCRProjectFilter
    filter_backends = [
        DjangoFilterBackend,
        filters.OrderingFilter,
        filters.SearchFilter,
    ]
    ordering = ["-date_created"]
    ordering_fields = [
        "project__metacode",
        "project__country__name",
        "project__lead_agency__name",
        "project__cluster__name",
        "project__project_type__name",
        "project__sector__name",
        "project__title",
        "date_created",
        "pcr__submission_date",
        "pcr__revised_submission_date",
        "pcr__approval_date",
    ]
    search_fields = [
        "project__code",
        "project__legacy_code",
        "project__metacode",
        "project__title",
    ]
    PCR_DETAIL_ACTIONS = [
        "retrieve",
        "update",
        "partial_update",
        "submit",
        "send_back_for_revision",
        "endorse",
        "versions",
        "download_supporting_evidence",
    ]
    # The nested objects of PCRDetailSerializer, avoids a query per nested row.
    # Only used for retrieve: the other actions modify the PCR, so the prefetched
    # objects could be stale in the response.
    PCR_DETAIL_PREFETCH = [
        Prefetch(
            "pcr_projects",
            queryset=PCRProject.objects.select_related(
                "project__submission_status"
            ).order_by("id"),
        ),
        "decisions",
        Prefetch(
            "overall_assessment_highlights",
            queryset=PCROverallAssessmentHighlight.objects.select_related(
                "agency"
            ).order_by("id"),
        ),
        Prefetch(
            "additional_comments",
            queryset=PCRAdditionalComment.objects.order_by("id"),
        ),
        Prefetch(
            "delay_causes",
            queryset=PCRDelayCause.objects.select_related(
                "agency", "delay_cluster"
            ).order_by("id"),
        ),
        Prefetch(
            "delay_causes__pcrdelaycauserootcause_set",
            queryset=PCRDelayCauseRootCause.objects.select_related(
                "root_cause"
            ).order_by("id"),
        ),
        Prefetch(
            "learned_lessons",
            queryset=PCRLearnedLesson.objects.select_related("agency").order_by("id"),
        ),
        Prefetch(
            "learned_lessons__pcrlearnedlessondescription_set",
            queryset=PCRLearnedLessonDescription.objects.select_related(
                "lesson"
            ).order_by("id"),
        ),
        Prefetch(
            "gender_mainstreamings",
            queryset=PCRGenderMainstreaming.objects.select_related("agency").order_by(
                "id"
            ),
        ),
        Prefetch(
            "future_project_recommendations",
            queryset=PCRFutureProjectRecommendation.objects.select_related(
                "agency"
            ).order_by("id"),
        ),
        Prefetch(
            "supporting_evidences",
            queryset=PCRSupportingEvidence.objects.select_related(
                "agency", "section"
            ).order_by("id"),
        ),
        Prefetch(
            "sustainable_development_goals",
            queryset=PCRSustainableDevelopmentGoal.objects.select_related(
                "agency"
            ).order_by("id"),
        ),
        Prefetch(
            "sustainable_development_goals__pcrsustainabledevelopmentgoaldescription_set",
            queryset=PCRSustainableDevelopmentGoalDescription.objects.select_related(
                "goal"
            ).order_by("id"),
        ),
    ]

    @property
    def permission_classes(self):
        if self.action in [
            "list",
            "list_filters",
            "export",
            "retrieve",
            "versions",
            "download_supporting_evidence",
        ]:
            return [HasPCRViewAccess]
        if self.action in [
            "create",
            "create_defaults",
            "update",
            "partial_update",
        ]:
            return [HasPCREditAccess]
        if self.action == "submit":
            return [HasPCRSubmitAccess]
        if self.action == "send_back_for_revision":
            return [HasPCRRequestAdjustmentsAccess]
        if self.action == "endorse":
            return [HasPCRApproveAccess]
        return [DenyAll]

    def get_serializer_class(self):
        match self.action:
            case "create" | "create_defaults":
                return PCRCreateSerializer
            case "retrieve" | "submit" | "send_back_for_revision" | "endorse":
                return PCRDetailSerializer
            case "versions":
                return PCRVersionSerializer
            case "update" | "partial_update":
                return PCRUpdateSerializer
            case "list" | "export":
                return PCRProjectListSerializer
            case _:
                raise ValueError(f"Unmapped or invalid action: '${self.action}'")

    def get_serializer_context(self):
        context = super().get_serializer_context()

        if "files" in self.request.FILES:
            files = self.request.FILES.getlist("files")
        else:
            files = list(self.request.FILES.values())

        context["files"] = files
        if self.action in [
            "list",
            "retrieve",
            "submit",
            "send_back_for_revision",
            "endorse",
        ]:
            # used to set editable on serializer
            context["edit_queryset_ids"] = set(
                self.filter_pcr_permissions_queryset(
                    PCR.objects.all(), results_for_edit=True
                ).values_list("id", flat=True)
            )
        if self.action == "list":
            # used to highlight the PCRs approved for the most recent meeting
            context["latest_meeting_approval_period"] = (
                get_latest_meeting_approval_period()
            )
        return context

    def filter_queryset(self, queryset):
        if self.action in self.PCR_DETAIL_ACTIONS:
            return queryset
        return super().filter_queryset(queryset)

    def _get_accessible_meta_projects(self):
        return get_pcr_accessible_meta_projects(cast(User, self.request.user))

    def filter_pcr_permissions_queryset(self, queryset, results_for_edit=False):
        return filter_pcr_permissions(
            cast(User, self.request.user),
            queryset,
            results_for_edit=results_for_edit
            or self.action in ["update", "partial_update"],
        )

    def get_queryset(self):
        if self.action in self.PCR_DETAIL_ACTIONS:
            # Archived versions can be viewed, but not edited or moved in the workflow
            manager_queryset = (
                PCR.objects.really_all()
                if self.action
                in ["retrieve", "versions", "download_supporting_evidence"]
                else PCR.objects.all()
            )
            queryset = manager_queryset.select_related("meta_project")
            if self.action == "retrieve":
                # before the pcr_projects lookups below, as it replaces "pcr_projects"
                queryset = queryset.select_related(
                    "meta_project__country", "latest_pcr"
                ).prefetch_related(*self.PCR_DETAIL_PREFETCH)
            queryset = queryset.prefetch_related(
                "pcr_projects",
                "pcr_projects__alternative_technologies",
                "pcr_projects__enterprises",
                "pcr_projects__equipments",
            )
            return self.filter_pcr_permissions_queryset(queryset)

        pcr_required_project = Project.objects.filter(
            pk=OuterRef("project_id")
        ).pcr_required_pcr_or_ad_hoc()
        queryset = (
            PCRProject.objects.select_related(
                "pcr",
                "project",
                "project__country",
                "project__country__parent",
                "project__country__parent__parent",
                "project__agency",
                "project__lead_agency",
                "project__cluster",
                "project__project_type",
                "project__sector",
            )
            .prefetch_related(
                "project__subsectors",
            )
            .filter(pcr__latest_pcr__isnull=True)
            .annotate(pcr_due_value=Exists(pcr_required_project))
        )
        return filter_pcr_projects_permissions(
            self.request.user, queryset, prefix="project__"
        )

    @staticmethod
    def _get_regions(queryset: QuerySet[PCRProject]):
        countries = (
            Country.objects.filter(
                id__in=queryset.values_list("project__country_id", flat=True)
            )
            .order_by("name")
            .distinct()
        )
        regions = get_country_regions()
        result = []
        for country in countries:
            result.append(
                regions.get(country.id, {"id": country.id, "name": country.name})
            )
        return sorted(result, key=lambda region: region["name"])

    @staticmethod
    def _get_categories(queryset: QuerySet[PCRProject]):
        category_labels = dict(Project.Category.choices)
        values = (
            queryset.exclude(project__category__isnull=True)
            .exclude(project__category="")
            .order_by("project__category")
            .values_list("project__category", flat=True)
            .distinct()
        )
        return [
            {"id": category, "name": category_labels.get(category, category)}
            for category in values
        ]

    @staticmethod
    def _get_related_values(queryset: QuerySet[PCRProject], field_name: str):
        values = (
            queryset.order_by(f"{field_name}__name")
            .values_list(f"{field_name}__id", f"{field_name}__name")
            .distinct()
        )
        return [{"id": pk, "name": name} for pk, name in values if pk is not None]

    @staticmethod
    def _get_pcr_due_values(queryset: QuerySet[PCRProject]):
        # order_by() clears the listing ordering, which would otherwise be added
        # to the DISTINCT and return one row per PCR project
        values = set(
            queryset.order_by().values_list("pcr_due_value", flat=True).distinct()
        )
        options = []
        if True in values:
            options.append({"id": "true", "name": "Yes"})
        if False in values:
            options.append({"id": "false", "name": "No"})
        return options

    @staticmethod
    def _get_cooperating_agencies(queryset: QuerySet[PCRProject]):
        values = (
            queryset.filter(project_has_cooperating_agency_q(prefix="project"))
            .order_by("project__agency__name")
            .values_list("project__agency_id", "project__agency__name")
            .distinct()
        )
        return [{"id": pk, "name": name} for pk, name in values if pk is not None]

    @action(methods=["GET"], detail=False)
    def list_filters(self, request, *args, **kwargs):
        queryset: QuerySet[PCRProject] = self.filter_queryset(self.get_queryset())
        result = {
            "region": self._get_regions(queryset),
            "country": self._get_related_values(queryset, "project__country"),
            "lead_agency": self._get_related_values(queryset, "project__lead_agency"),
            "cooperating_agency": self._get_cooperating_agencies(queryset),
            "cluster": self._get_related_values(queryset, "project__cluster"),
            "project_type": self._get_related_values(queryset, "project__project_type"),
            "sector": self._get_related_values(queryset, "project__sector"),
            "subsector": self._get_related_values(queryset, "project__subsectors"),
            "category": self._get_categories(queryset),
            "pcr_due": self._get_pcr_due_values(queryset),
        }
        return Response(result)

    @extend_schema(
        description="""
        Export the PCR submission log as xlsx. The same filters as the listing
        are applied. Archived PCR versions are not included.
        """,
        responses={
            (
                status.HTTP_200_OK,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ): OpenApiTypes.BINARY
        },
    )
    @action(methods=["GET"], detail=False)
    def export(self, request, *args, **kwargs):
        # only the relations used by the writer, the listing ones are not needed
        queryset = (
            self.filter_queryset(self.get_queryset())
            .select_related(None)
            .select_related("pcr", "project__country", "project__cluster")
            .prefetch_related(None)
        )
        wb = openpyxl.Workbook()
        PCRSubmissionLogWriter(wb).write(queryset)

        # delete default sheet
        del wb[wb.sheetnames[0]]

        return workbook_response("PCR submission log", wb)

    @staticmethod
    def _build_initial_data(meta_project, pcr):
        if pcr:
            return {
                "meta_project_id": meta_project.id,
                "country": meta_project.country.id,
                "decisions": [decision.id for decision in pcr.decisions.all()],
                "project_date_approved": pcr.project_date_approved,
                "project_date_completion": pcr.project_date_completion,
                "phase_out_ods_approved": pcr.phase_out_ods_approved,
                "phase_out_ods_actual": pcr.phase_out_ods_actual,
                "phase_out_co2_eq_t_approved": pcr.phase_out_co2_eq_t_approved,
                "phase_out_co2_eq_t_actual": pcr.phase_out_co2_eq_t_actual,
                "impact_indicators": represent_impact_indicators(pcr.impact_indicators),
            }

        # the projects pending approval have no approval data yet
        approved_projects = meta_project.projects.for_pcr().filter(
            submission_status__name="Approved"
        )
        first_project = approved_projects.order_by("date_created").first()
        first_project_version_3_date_approved = (
            getattr(first_project.get_version(3), "date_approved", None)
            if first_project
            else None
        )
        return {
            "meta_project_id": meta_project.id,
            "country": meta_project.country.id,
            "decisions": [
                project.post_excom_decision.id
                for project in approved_projects.filter(
                    post_excom_decision__isnull=False
                )
            ],
            "project_date_approved": first_project_version_3_date_approved,
            "project_date_completion": (
                first_project.date_completion if first_project else None
            ),
            **get_pcr_phase_out(meta_project),
            "impact_indicators": represent_impact_indicators(
                build_impact_indicators(meta_project.projects.for_pcr())
            ),
        }

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="meta_project_id",
                location=OpenApiParameter.QUERY,
                description="""Returns the initial information for the PCR
                            Overview section using meta project information""",
                type=OpenApiTypes.INT,
                required=True,
            ),
            OpenApiParameter(
                name="pcr_id",
                location=OpenApiParameter.QUERY,
                description="""If the PCR already exists, it will first attempt
                                to get the information from the PCR fields""",
                type=OpenApiTypes.INT,
                required=False,
            ),
        ],
    )
    @extend_schema(request=None, responses={200: OpenApiTypes.BINARY})
    @action(
        methods=["GET"],
        detail=True,
        url_path=r"supporting-evidences/(?P<evidence_id>\d+)/download",
    )
    def download_supporting_evidence(self, request, *args, evidence_id=None, **kwargs):
        """
        Download a PCR supporting evidence file. The files live in the protected
        storage, so they can't be served directly by nginx.
        """
        evidence = get_object_or_404(
            self.get_object().supporting_evidences, pk=evidence_id
        )
        if not evidence.file or not evidence.file.storage.exists(evidence.file.name):
            raise Http404("File not found.")
        return FileResponse(
            evidence.file.open("rb"),
            as_attachment=True,
            filename=evidence.filename or evidence.file.name.rsplit("/", 1)[-1],
        )

    @action(methods=["GET"], detail=False, url_path="create")
    def create_defaults(self, request, *_args, **_kwargs):
        meta_project_id = request.query_params.get("meta_project_id")
        if not meta_project_id:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        meta_project = get_object_or_404(
            self._get_accessible_meta_projects(), pk=meta_project_id
        )

        pcr_id = request.query_params.get("pcr_id")
        pcr = None
        if pcr_id:
            pcr = get_object_or_404(
                self.filter_pcr_permissions_queryset(PCR.objects.really_all()),
                pk=pcr_id,
            )
        elif error := get_last_tranche_error(meta_project):
            # A new PCR can't be raised until the last tranche indicators are filled
            return Response(error, status=status.HTTP_400_BAD_REQUEST)
        initial_data = self._build_initial_data(meta_project, pcr)
        return Response(initial_data)

    @extend_schema(
        description="""
        This endpoint is used create a PCR with all its nested objects.
        The PCRSupportingEvidence also receives files and as such, the endpoint
        will receive data in the multipart/form-data format.
        """,
        request={
            "multipart/form-data": inline_serializer(
                name="MultipleFilesValidationRequest",
                fields={
                    "files": serializers.ListField(
                        child=serializers.FileField(),
                        required=True,
                        help_text="List of documents",
                    ),
                    "metadata": PCRCreateSerializer(),
                },
            )
        },
    )
    def create(self, request, *_args, **_kwargs):
        raw_metadata = request.data.get("metadata")
        if isinstance(raw_metadata, str):
            try:
                metadata = json.loads(raw_metadata)
            except Exception:
                return Response(
                    {"detail": "invalid metadata JSON"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            metadata = raw_metadata or {}

        serializer = self.get_serializer(data=metadata)
        serializer.is_valid(raise_exception=True)
        if (
            not self._get_accessible_meta_projects()
            .filter(pk=serializer.validated_data["meta_project"].pk)
            .exists()
        ):
            return Response(
                {"error": "You do not have access to this meta project."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if error := get_last_tranche_error(serializer.validated_data["meta_project"]):
            return Response(error, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data, status=status.HTTP_201_CREATED, headers=headers
        )

    @extend_schema(
        description="""
        This endpoint updates a PCR with all its nested objects.
        The PCRSupportingEvidence also receives files and as such, the endpoint
        will receive data in the multipart/form-data format.
        """,
        request={
            "multipart/form-data": inline_serializer(
                name="MultipleFilesValidationRequestUpdate",
                fields={
                    "files": serializers.ListField(
                        child=serializers.FileField(),
                        required=False,
                        help_text="List of documents",
                    ),
                    "metadata": PCRUpdateSerializer(),
                },
            )
        },
    )
    def update(self, request, *args, **kwargs):
        raw_metadata = request.data.get("metadata")
        if isinstance(raw_metadata, str):
            try:
                metadata = json.loads(raw_metadata)
            except Exception:
                return Response(
                    {"detail": "invalid metadata JSON"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            metadata = raw_metadata or {}

        instance = self.get_object()
        if not instance.is_editable:
            return Response(
                {"error": "The final version of the PCR can no longer be edited."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = self.get_serializer(
            instance, data=metadata, partial=kwargs.get("partial", False)
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_200_OK, headers=headers)
