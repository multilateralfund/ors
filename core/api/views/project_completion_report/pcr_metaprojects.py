from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from django.db.models import Exists, OuterRef, Prefetch, QuerySet
from django.db.models.expressions import RawSQL
from django_filters.rest_framework import DjangoFilterBackend
import openpyxl

from rest_framework.decorators import action
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from core.api.export.project_completion_report import (
    PCRDueWriter,
    PCRSubmissionEventLogWriter,
)
from core.api.filters.project import (
    ProjectFilter,
    ProjectFilterBackend,
    completed_meta_projects,
    project_has_cooperating_agency_q,
)
from core.api.permissions import (
    DenyAll,
    HasPCRMarkPCRDueAccess,
    HasPCRViewAccess,
)
from core.api.serializers.pcr_export import (
    PCRExportCreateSerializer,
    PCRExportSerializer,
)
from core.api.serializers.project_completion_report import (
    HISTORY_DESCRIPTION_SAVE,
    PCRMetaProjectSerializer,
    PCRProjectSetAdHocOrPcrDueSerializer,
    PCRSubmissionLogSerializer,
)
from core.api.utils import workbook_response
from core.api.views.project_completion_report.utils import (
    filter_pcr_permissions,
    filter_pcr_projects_permissions,
    get_latest_meeting_approval_period,
)
from core.api.views.utils import get_available_values, get_country_regions
from core.models.annual_project_report import AnnualProjectReport
from core.models.country import Country
from core.models.project import MetaProject, Project
from core.models.project_completion_report import (
    OLD_IndividualPCR,
    OLD_PCR,
    PCR,
    PCRExport,
    PCRHistory,
)
from core.tasks import run_pcr_export


def get_regions(queryset: QuerySet[Project]):
    countries = Country.objects.filter(
        id__in=queryset.values_list("country_id", flat=True)
    ).distinct()
    regions = get_country_regions()
    result = {}
    for country in countries:
        region = regions.get(country.id, {"id": country.id, "name": country.name})
        result[region["id"]] = region
    return sorted(result.values(), key=lambda region: region["name"])


def get_cooperating_agencies(queryset: QuerySet[Project]):
    return get_available_values(
        queryset.filter(project_has_cooperating_agency_q()), "agency"
    )


def get_subsectors(queryset: QuerySet[Project]):
    values = (
        queryset.order_by("subsectors__name")
        .values_list("subsectors__id", "subsectors__name")
        .distinct()
    )
    return [{"id": pk, "name": name} for pk, name in values if pk is not None]


def get_completed_only(queryset: QuerySet[Project]):
    is_completed = queryset.filter(meta_project__in=completed_meta_projects())
    options = []
    if is_completed.exists():
        options.append({"id": "Yes", "name": "Completed"})
    if queryset.exclude(id__in=is_completed.values("id")).exists():
        options.append({"id": "No", "name": "Not completed"})
    return options


def get_meta_project_flag_options(queryset: QuerySet[Project], field_name: str):
    # order_by() clears the default Project ordering, which would otherwise be
    # added to the DISTINCT and return one row per project
    values = set(
        queryset.order_by()
        .values_list(f"meta_project__{field_name}", flat=True)
        .distinct()
    )
    options = []
    if True in values:
        options.append({"id": "Yes", "name": "Yes"})
    if False in values:
        options.append({"id": "No", "name": "No"})
    return options


def get_categories(queryset: QuerySet[Project]):
    category_labels = dict(Project.Category.choices)
    values = (
        queryset.exclude(category__isnull=True)
        .exclude(category="")
        .order_by("category")
        .values_list("category", flat=True)
        .distinct()
    )
    return [
        {"id": category, "name": category_labels.get(category, category)}
        for category in values
    ]


def get_pcr_statuses(queryset: QuerySet[Project]):
    # PCR.objects only returns the current PCR versions
    meta_projects = queryset.values("meta_project")
    statuses = (
        set(
            PCR.objects.filter(meta_project__in=meta_projects).values_list(
                "status", flat=True
            )
        )
        | set(
            OLD_PCR.objects.filter(meta_project__in=meta_projects).values_list(
                "status", flat=True
            )
        )
        | set(
            OLD_IndividualPCR.objects.filter(
                project__meta_project__in=meta_projects
            ).values_list("status", flat=True)
        )
    )
    return [
        {"id": value, "name": label}
        for value, label in PCR.Status.choices
        if value in statuses
    ]


def get_pcr_submission_years(queryset: QuerySet[Project]):
    # PCR.objects only returns the current PCR versions
    meta_projects = queryset.values("meta_project")
    years = (
        set(
            PCR.objects.filter(
                meta_project__in=meta_projects, submission_date__isnull=False
            ).values_list("submission_date__year", flat=True)
        )
        | set(
            OLD_PCR.objects.filter(
                meta_project__in=meta_projects, submission_date__isnull=False
            ).values_list("submission_date__year", flat=True)
        )
        | set(
            OLD_IndividualPCR.objects.filter(
                project__meta_project__in=meta_projects, submission_date__isnull=False
            ).values_list("submission_date__year", flat=True)
        )
    )
    return [{"id": year, "name": str(year)} for year in sorted(years, reverse=True)]


class PCRMetaprojectsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint that allows a listing of metaprojects (including their projects) to
    allow the creation of a project completion report (PCR) for each project in the metaproject.
    """

    filter_backends = [
        ProjectFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
    ]
    serializer_class = PCRMetaProjectSerializer
    # Applied on the projects, a meta project is listed if any project matches
    search_fields = [
        "code",
        "legacy_code",
        "metacode",
        "meta_project__umbrella_code",
        "country__name",
        "title",
        "meta_project__pcrs__delay_causes__root_causes_of_delay__name",
        "meta_project__pcrs__learned_lessons__lessons__name",
    ]
    ORDERING_FIELDS = ["pcr_due", "umbrella_code"]
    SUBMISSION_LOG_ORDERING_FIELDS = {
        "created_at": "created_at",
        "umbrella_code": "pcr__meta_project__umbrella_code",
        "country": "pcr__meta_project__country__name",
        "lead_agency": "pcr__meta_project__lead_agency__name",
    }

    @property
    def permission_classes(self):
        if self.action in [
            "list",
            "retrieve",
            "list_filters",
            "export_pcr_due",
            "export_pcrs",
            "submission_log",
            "export_submission_log",
        ]:
            return [HasPCRViewAccess]
        if self.action == "set_pcr_or_ad_hoc":
            return [HasPCRMarkPCRDueAccess]
        return [DenyAll]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.action in ["list", "retrieve", "submission_log"]:
            # used to set pcr_editable on serializer
            context["edit_queryset_ids"] = set(
                filter_pcr_permissions(
                    self.request.user, PCR.objects.all(), results_for_edit=True
                ).values_list("id", flat=True)
            )
        if self.action in ["list", "retrieve"]:
            # used to highlight the PCRs approved for the most recent meeting
            context["latest_meeting_approval_period"] = (
                get_latest_meeting_approval_period()
            )
        return context

    def _get_filtered_projects_queryset(self, params):
        projects_queryset = filter_pcr_projects_permissions(
            self.request.user,
            Project.objects.for_pcr(),
        )
        project_filter = ProjectFilter(params, queryset=projects_queryset)
        filtered_projects_qs = project_filter.qs

        search_filter = filters.SearchFilter()
        # SearchFilter expects a view instance, so pass self
        return search_filter.filter_queryset(self.request, filtered_projects_qs, self)

    def _get_meta_projects_queryset(self, filtered_projects_qs):
        # Filtering on the meta project ids, not joining the projects, avoids
        # a slow nested loop on the listing (with the pcr_submitted filter)
        return MetaProject.objects.filter(
            # not listed if all the projects are pending approval
            Exists(
                Project.objects.filter(
                    meta_project=OuterRef("pk"), submission_status__name="Approved"
                )
            ),
            is_draft=False,
            id__in=filtered_projects_qs.values("meta_project_id"),
        ).exclude(
            Exists(Project.objects.filter(meta_project=OuterRef("pk"), pcr_waived=True))
        )

    def _get_ordering(self, params):
        ordering = [
            field
            for field in params.get("ordering", "").replace(" ", "").split(",")
            if field.lstrip("-") in self.ORDERING_FIELDS
        ]
        # The PCR due meta projects are listed first by default
        return [*(ordering or ["-pcr_due"]), "umbrella_code", "id"]

    def _get_submission_log_ordering(self, params):
        ordering = []
        for field in params.get("ordering", "").replace(" ", "").split(","):
            db_field = self.SUBMISSION_LOG_ORDERING_FIELDS.get(field.lstrip("-"))
            if db_field:
                ordering.append(f"-{db_field}" if field.startswith("-") else db_field)
        # The most recent events are listed first by default
        return [*(ordering or ["-created_at"]), "-id"]

    def get_submission_log_queryset(self, params):
        """
        The PCR history events (except the saves) of the meta projects in the
        listing, with the same filters.
        """
        filtered_projects_qs = self._get_filtered_projects_queryset(params)
        meta_projects = self._get_meta_projects_queryset(filtered_projects_qs)
        return (
            PCRHistory.objects.filter(pcr__meta_project__in=meta_projects.values("id"))
            .exclude(description=HISTORY_DESCRIPTION_SAVE)
            .select_related(
                "user",
                "pcr__meta_project__country",
                "pcr__meta_project__lead_agency",
            )
            .order_by(*self._get_submission_log_ordering(params))
        )

    def get_queryset(self, params=None):
        if params is None:
            params = self.request.GET
        filtered_projects_qs = self._get_filtered_projects_queryset(params)

        prefetch = Prefetch(
            "projects",
            queryset=filtered_projects_qs.select_related(
                "agency",
                "cluster",
                "country",
                "project_type",
                "sector",
                "meeting",
                "status",
                "submission_status",
            ).prefetch_related(
                Prefetch(
                    "annual_reports",
                    queryset=AnnualProjectReport.objects.filter(
                        report__progress_report__endorsed=True
                    )
                    .select_related("report__progress_report")
                    .order_by("-report__progress_report__year"),
                    to_attr="prefetched_endorsed_aprs",
                )
            ),
            to_attr="filtered_projects",
        )

        # all the projects, as the legacy PCR is not affected by the filters
        old_individual_pcr_prefetch = Prefetch(
            "projects",
            queryset=Project.objects.filter(
                old_individual_pcr__isnull=False
            ).select_related("old_individual_pcr"),
            to_attr="projects_with_old_individual_pcr",
        )

        queryset = (
            self._get_meta_projects_queryset(filtered_projects_qs)
            .select_related("cluster", "lead_agency", "old_pcr")
            .prefetch_related(prefetch, old_individual_pcr_prefetch)
            .order_by(*self._get_ordering(params))
        )
        return queryset

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="ordering",
                location=OpenApiParameter.QUERY,
                description=(
                    "Comma separated fields to order by, prefixed with '-' for "
                    "descending order: pcr_due, umbrella_code. "
                    "Defaults to '-pcr_due' (the PCR due meta projects first). "
                    "Ties are ordered by umbrella_code."
                ),
                type=OpenApiTypes.STR,
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        # Get the filtered MetaProjects with prefetched filtered_project
        queryset = self.get_queryset()

        # Manually paginate if pagination is enabled
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        # not detected as a list view, so the listing filters are not added otherwise
        filters=True,
        parameters=[
            OpenApiParameter(
                name="pcr_due_union",
                location=OpenApiParameter.QUERY,
                description=(
                    "When true, the pcr_due filter is ignored and the values are "
                    "obtained from the union of the PCR due and not PCR due listings."
                ),
                type=OpenApiTypes.BOOL,
            ),
        ],
    )
    @action(methods=["GET"], detail=False)
    def list_filters(self, request, *args, **kwargs):
        """
        List available filter values for the PCR metaprojects listing. The same
        filters as in the main list endpoint should be used here as well for the
        same results.
        """
        params = request.query_params.copy()
        if params.get("pcr_due_union", "false").lower() == "true":
            # the same filter is used by the PCR due and not PCR due listings
            params["pcr_due"] = "Yes,No"
        filtered_projects_qs = self._get_filtered_projects_queryset(params)
        # only the projects shown in the listing
        project_ids = list(
            filtered_projects_qs.filter(
                meta_project__in=self._get_meta_projects_queryset(filtered_projects_qs)
            )
            .order_by()
            .values_list("id", flat=True)
            .distinct()
        )
        # The filters (permissions, PCR submitted, search etc.) are expensive, so
        # they are evaluated once instead of in each of the option queries below
        # unnest() sends the ids as a single array parameter, not one per id
        queryset = Project.objects.filter(
            id__in=RawSQL("SELECT unnest(%s::bigint[])", (project_ids,))
        )
        result = {
            "region": get_regions(queryset),
            "country": get_available_values(queryset, "country"),
            "lead_agency": get_available_values(queryset, "lead_agency"),
            "cooperating_agency": get_cooperating_agencies(queryset),
            "cluster": get_available_values(queryset, "cluster"),
            "project_type": get_available_values(queryset, "project_type"),
            "sector": get_available_values(queryset, "sector"),
            "subsector": get_subsectors(queryset),
            "category": get_categories(queryset),
            "status": get_available_values(queryset, "status"),
            "completed_only": get_completed_only(queryset),
            "pcr_status": get_pcr_statuses(queryset),
            "pcr_submission_year": get_pcr_submission_years(queryset),
            "pcr_due": get_meta_project_flag_options(queryset, "pcr_due"),
            "ad_hoc_pcr": get_meta_project_flag_options(queryset, "ad_hoc_pcr"),
        }
        return Response(result)

    @extend_schema(
        description="""
        Export the PCR due listing as xlsx. The same filters as the listing are
        applied, except pcr_due, which is always 'Yes'. Pagination is ignored.
        """,
        filters=True,
        responses={
            (
                status.HTTP_200_OK,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ): OpenApiTypes.BINARY
        },
    )
    @action(methods=["GET"], detail=False)
    def export_pcr_due(self, request, *args, **kwargs):
        params = request.query_params.copy()
        params["pcr_due"] = "Yes"
        queryset = self.get_queryset(params)
        data = self.get_serializer(queryset, many=True).data

        wb = openpyxl.Workbook()
        PCRDueWriter(wb).write(data)

        # delete default sheet
        del wb[wb.sheetnames[0]]

        return workbook_response("PCR due", wb)

    @extend_schema(
        description="""
        The PCR submission log: the history events of all the PCRs (created,
        submitted, resubmitted, sent back for revision, endorsed), the saves are not
        included. `status` and `version` are the ones the PCR had after the event.
        The same filters as the listing are applied, so the users only see the
        events of the PCRs they can access. Paginated with limit/offset.
        """,
        filters=True,
        parameters=[
            OpenApiParameter(
                name="ordering",
                location=OpenApiParameter.QUERY,
                description=(
                    "Comma separated fields to order by, prefixed with '-' for "
                    "descending order: created_at, umbrella_code, country, "
                    "lead_agency. Defaults to '-created_at' (the most recent first)."
                ),
                type=OpenApiTypes.STR,
            ),
        ],
        responses={status.HTTP_200_OK: PCRSubmissionLogSerializer(many=True)},
    )
    @action(methods=["GET"], detail=False)
    def submission_log(self, request, *args, **kwargs):
        queryset = self.get_submission_log_queryset(request.query_params)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PCRSubmissionLogSerializer(
                page, many=True, context=self.get_serializer_context()
            )
            return self.get_paginated_response(serializer.data)
        serializer = PCRSubmissionLogSerializer(
            queryset, many=True, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    @extend_schema(
        description="""
        Export the PCR submission log as xlsx, with the same filters and ordering.
        Pagination is ignored.
        """,
        filters=True,
        responses={
            (
                status.HTTP_200_OK,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ): OpenApiTypes.BINARY
        },
    )
    @action(methods=["GET"], detail=False)
    def export_submission_log(self, request, *args, **kwargs):
        queryset = self.get_submission_log_queryset(request.query_params)

        wb = openpyxl.Workbook()
        PCRSubmissionEventLogWriter(wb).write(queryset)

        # delete default sheet
        del wb[wb.sheetnames[0]]

        return workbook_response("PCR submission log", wb)

    @extend_schema(
        description="""
        Start a bulk export of the PCRs of the listing (the same filters and
        ordering, pagination is ignored). The export is generated in the background:
        poll `pcr-exports/{id}/` until it is completed, then download it from
        `pcr-exports/{id}/download/`. PDF and Word: a ZIP with one file per PCR,
        the legacy PCRs as their original PDFs. Excel: one workbook with all the
        PCRs, without the legacy ones.
        """,
        filters=True,
        request=PCRExportCreateSerializer,
        responses={status.HTTP_201_CREATED: PCRExportSerializer},
    )
    @action(methods=["POST"], detail=False)
    def export_pcrs(self, request, *args, **kwargs):
        serializer = PCRExportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Only the meta projects with a (current or legacy) PCR
        has_pcr = (
            Exists(PCR.objects.filter(meta_project=OuterRef("pk")))
            | Exists(OLD_PCR.objects.filter(meta_project=OuterRef("pk")))
            | Exists(
                OLD_IndividualPCR.objects.filter(project__meta_project=OuterRef("pk"))
            )
        )
        meta_project_ids = list(
            self.get_queryset().filter(has_pcr).values_list("id", flat=True)
        )
        if not meta_project_ids:
            return Response(
                {"detail": "No PCRs match the filters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        export = PCRExport.objects.create(
            created_by=request.user,
            output_format=serializer.validated_data["output_format"],
            sections=serializer.validated_data["sections"],
            meta_project_ids=meta_project_ids,
        )
        run_pcr_export.delay(export.id)
        return Response(
            PCRExportSerializer(export).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        description="""
        Allows editing only the actual fields of the project. Available only for 'Approved' projects.
        """,
        request=PCRProjectSetAdHocOrPcrDueSerializer,
        responses={
            status.HTTP_200_OK: None,
            status.HTTP_400_BAD_REQUEST: "Bad request",
        },
    )
    @action(methods=["POST"], detail=False)
    def set_pcr_or_ad_hoc(self, request, *args, **kwargs):
        serializer = PCRProjectSetAdHocOrPcrDueSerializer(
            data=request.data, partial=True
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        meta_projects = serializer.validated_data.get("meta_projects", [])
        if not request.user.is_superuser:
            accessible_meta_project_ids = set(
                filter_pcr_projects_permissions(request.user, Project.objects.all())
                .filter(meta_project__in=meta_projects)
                .values_list("meta_project_id", flat=True)
            )
            if any(mp.id not in accessible_meta_project_ids for mp in meta_projects):
                return Response(
                    {"error": "You do not have access to all the meta projects."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        for meta_project in meta_projects:
            if serializer.validated_data.get("pcr_due", None) is not None:
                meta_project.pcr_due = serializer.validated_data.get("pcr_due", False)
                meta_project.pcr_due_date = serializer.validated_data.get(
                    "pcr_due_date", None
                )
                meta_project.save()
            if serializer.validated_data.get("ad_hoc_pcr", None) is not None:
                meta_project.ad_hoc_pcr = serializer.validated_data.get(
                    "ad_hoc_pcr", False
                )
                meta_project.save()
        return Response({}, status=status.HTTP_200_OK)
