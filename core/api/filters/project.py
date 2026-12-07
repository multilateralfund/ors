from django.db.models import F, Q, Exists, OuterRef
from django_filters import rest_framework as filters
from django_filters.fields import CSVWidget
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema_field
from core.models.agency import Agency
from core.models.country import Country
from core.models.meeting import Meeting
from core.models.project import (
    MetaProject,
    Project,
)
from core.models.project_completion_report import (
    OLD_IndividualPCR,
    OLD_PCR,
    PCR,
    PCRProject,
)
from core.models.project_metadata import (
    ProjectCluster,
    ProjectSector,
    ProjectStatus,
    ProjectSubmissionStatus,
    ProjectSubSector,
    ProjectType,
)
from core.models.utils import SubstancesType

# pylint: disable=W0613


class NumberInFilter(filters.BaseInFilter, filters.NumberFilter):
    pass


def project_has_cooperating_agency_q(prefix=""):
    pref = f"{prefix}__" if prefix else ""
    return Q(**{f"{pref}lead_agency_submitting_on_behalf": True}) & (
        Q(**{f"{pref}lead_agency_id__isnull": True})
        | ~Q(**{f"{pref}lead_agency_id": F(f"{pref}agency_id")})
    )


def completed_meta_projects():
    """
    Meta projects with all their projects completed, financially completed or
    transferred.
    """
    invalid_entries = Project.objects.filter(
        meta_project_id=OuterRef("pk"),
    ).exclude(status__name__in=MetaProject.COMPLETED_PROJECT_STATUSES)
    return MetaProject.objects.filter(~Exists(invalid_entries))


class ProjectFilterBackend(DjangoFilterBackend):
    def get_filterset_class(self, view, queryset=None):
        return ProjectFilter


class MetaProjectFilter(filters.FilterSet):
    """
    Filter for meta projects
    """

    class Meta:
        model = MetaProject
        fields = ["code", "type"]


class ProjectFilter(filters.FilterSet):
    """
    Filter for projects
    """

    country_id = filters.ModelMultipleChoiceFilter(
        field_name="country",
        queryset=Country.objects.all(),
        widget=CSVWidget,
    )
    region_id = filters.ModelMultipleChoiceFilter(
        field_name="country__parent",
        queryset=Country.objects.filter(location_type="Region"),
        widget=CSVWidget,
        method="filter_region",
    )
    status_id = filters.ModelMultipleChoiceFilter(
        field_name="status",
        queryset=ProjectStatus.objects.all(),
        widget=CSVWidget,
    )
    submission_status_id = filters.ModelMultipleChoiceFilter(
        field_name="submission_status",
        queryset=ProjectSubmissionStatus.objects.all(),
        widget=CSVWidget,
    )
    sector_id = filters.ModelMultipleChoiceFilter(
        field_name="sector_id",
        queryset=ProjectSector.objects.all(),
        widget=CSVWidget,
    )
    subsectors = filters.ModelMultipleChoiceFilter(
        field_name="subsectors",
        queryset=ProjectSubSector.objects.all(),
        widget=CSVWidget,
    )
    project_type_id = filters.ModelMultipleChoiceFilter(
        field_name="project_type",
        queryset=ProjectType.objects.all(),
        widget=CSVWidget,
    )
    substance_type = filters.MultipleChoiceFilter(
        choices=SubstancesType.choices,
        widget=CSVWidget,
    )
    agency_id = filters.ModelMultipleChoiceFilter(
        field_name="agency",
        queryset=Agency.objects.all(),
        widget=CSVWidget,
    )
    cooperating_agency_id = filters.ModelMultipleChoiceFilter(
        field_name="cooperating_agencies",
        queryset=Agency.objects.all(),
        widget=CSVWidget,
    )
    lead_agency_id = filters.ModelMultipleChoiceFilter(
        field_name="lead_agency",
        queryset=Agency.objects.all(),
        widget=CSVWidget,
    )
    meta_project_id = filters.ModelMultipleChoiceFilter(
        field_name="meta_project",
        queryset=MetaProject.objects.all(),
        widget=CSVWidget,
        help_text=(
            "Comma separated meta project ids, e.g. to export a single PCR from "
            "the PCR view"
        ),
    )

    pcr_submission_date = filters.DateFromToRangeFilter(
        method="filter_pcr_submission_date",
        help_text="Filter by PCR submission date range. Format: YYYY-MM-DD",
    )  ### pcr submission date
    pcr_submission_year = NumberInFilter(
        method="filter_pcr_submission_year",
        help_text="Filter by the year(s) the PCR was submitted, comma separated",
    )
    pcr_due_by_rules = filters.MultipleChoiceFilter(
        choices=[
            ("Yes", True),
            ("No", False),
        ],
        widget=CSVWidget,
        method="filter_pcr_due_by_rules",
    )

    pcr_due = extend_schema_field({"type": "string", "enum": ["Yes", "No"]})(
        filters.MultipleChoiceFilter(
            choices=[
                ("Yes", "Yes"),
                ("No", "No"),
            ],
            widget=CSVWidget,
            method="filter_pcr_due",
        )
    )
    completed_only = filters.MultipleChoiceFilter(
        choices=[
            ("Yes", "Yes"),
            ("No", "No"),
        ],
        widget=CSVWidget,
        method="filter_completed_only",
    )

    ad_hoc_pcr = filters.MultipleChoiceFilter(
        choices=[
            ("Yes", "Yes"),
            ("No", "No"),
        ],
        widget=CSVWidget,
        method="filter_ad_hoc_pcr",
    )
    pcr_status = filters.MultipleChoiceFilter(
        choices=PCR.Status.choices,
        widget=CSVWidget,
        method="filter_pcr_status",
    )
    pcr_submitted = filters.MultipleChoiceFilter(
        choices=[
            ("Yes", True),
            ("No", False),
            ("N/A", None),
        ],
        widget=CSVWidget,
        method="filter_pcr_submitted",
    )
    meeting_id = filters.ModelMultipleChoiceFilter(
        field_name="meeting",
        queryset=Meeting.objects.all(),
        widget=CSVWidget,
    )
    cluster_id = filters.ModelMultipleChoiceFilter(
        field_name="cluster",
        queryset=ProjectCluster.objects.all(),
        widget=CSVWidget,
    )
    cooperating_agency_id = filters.ModelMultipleChoiceFilter(
        widget=CSVWidget,
        queryset=Agency.objects.all(),
        method="filter_cooperating_agency_id",
    )
    blanket_or_individual_consideration = filters.MultipleChoiceFilter(
        field_name="blanket_or_individual_consideration",
        choices=[
            ("individual", True),
            ("blanket", False),
            ("N/A", None),
        ],
        widget=CSVWidget,
        method="filter_blanket_or_individual_consideration",
    )
    category = filters.MultipleChoiceFilter(
        field_name="category",
        choices=Project.Category.choices,
        widget=CSVWidget,
    )
    date_received = filters.DateFromToRangeFilter(field_name="date_received")
    meta_project__isnull = filters.BooleanFilter(
        field_name="meta_project",
        lookup_expr="isnull",
    )
    exclude_projects = filters.ModelMultipleChoiceFilter(
        field_name="id",
        queryset=Project.objects.all(),
        widget=CSVWidget,
        method="filter_exclude_project",
    )  # exludes given project and the projects with the same meta project

    updated_since = filters.DateFilter(
        field_name="date_updated",
        lookup_expr="gte",
        help_text="Return projects updated on or after this date (YYYY-MM-DD)",
    )

    def filter_blanket_or_individual_consideration(self, queryset, name, value):
        if not value:
            return queryset
        query_filters = Q()
        for option in value:
            if option.lower() == "individual":
                query_filters |= Q(**{name: "individual"})
            elif option.lower() == "blanket":
                query_filters |= Q(**{name: "blanket"})
            elif option.lower() == "n/a":
                query_filters |= Q(**{f"{name}__isnull": True})
        if not query_filters:
            return queryset
        return queryset.filter(query_filters)

    def filter_exclude_project(self, queryset, name, value):
        if not value:
            return queryset
        queryset = queryset.exclude(id__in=[proj.id for proj in value])
        # exclude the meta projects associated with the given projects
        meta_project_ids = Project.objects.filter(
            id__in=[proj.id for proj in value], meta_project__isnull=False
        ).values_list("meta_project__id", flat=True)
        if meta_project_ids:
            queryset = queryset.exclude(meta_project__id__in=meta_project_ids)
        return queryset

    def filter_region(self, queryset, name, value):
        if not value:
            return queryset
        region_ids = [r.id for r in value]
        return queryset.filter(
            Q(country__parent__in=region_ids)
            | Q(country__parent__parent__in=region_ids)
        )

    @staticmethod
    def _filter_by_pcr_submission_date(queryset, date_filters):
        """
        Filter on the submission date of the PCR (new or legacy) of the projects.
        `date_filters` are lookups on `submission_date`, e.g. {"gte": date}.
        """
        # Only the current PCR version is checked, archived versions are ignored
        pcr_project_filters = {"pcr__latest_pcr__isnull": True}
        old_pcr_filters = {}
        for lookup, value in date_filters.items():
            pcr_project_filters[f"pcr__submission_date__{lookup}"] = value
            old_pcr_filters[f"submission_date__{lookup}"] = value
        # Legacy PCRs are linked to the meta project, not to its projects; the
        # legacy individual PCRs count for the meta project of their project
        return queryset.filter(
            Exists(
                PCRProject.objects.filter(project=OuterRef("pk"), **pcr_project_filters)
            )
            | Exists(
                OLD_PCR.objects.filter(
                    meta_project=OuterRef("meta_project"), **old_pcr_filters
                )
            )
            | Exists(
                OLD_IndividualPCR.objects.filter(
                    project__meta_project=OuterRef("meta_project"), **old_pcr_filters
                )
            )
        )

    def filter_pcr_submission_date(self, queryset, name, value):
        date_filters = {}
        if value.start:
            date_filters["gte"] = value.start
        if value.stop:
            date_filters["lte"] = value.stop
        return self._filter_by_pcr_submission_date(queryset, date_filters)

    def filter_pcr_submission_year(self, queryset, name, value):
        if not value:
            return queryset
        years = [int(year) for year in value]
        return self._filter_by_pcr_submission_date(queryset, {"year__in": years})

    def filter_pcr_submitted(self, queryset, name, value):
        if not value:
            return queryset
        query_filters = Q()
        # Legacy PCRs are linked to the meta project, not to its projects; the
        # legacy individual PCRs count for the meta project of their project
        has_old_pcr = Exists(
            OLD_PCR.objects.filter(meta_project=OuterRef("meta_project"))
        ) | Exists(
            OLD_IndividualPCR.objects.filter(
                project__meta_project=OuterRef("meta_project")
            )
        )
        for option in value:
            if option == "Yes":
                # Exists avoids duplicated rows for PCRs with archived versions
                query_filters |= Q(
                    Exists(PCRProject.objects.filter(project=OuterRef("pk")))
                ) | Q(has_old_pcr)
            elif option in ["No", "N/A"]:
                query_filters |= Q(pcr_projects__isnull=True) & ~Q(has_old_pcr)
        if not query_filters:
            return queryset
        return queryset.filter(query_filters)

    def filter_pcr_status(self, queryset, name, value):
        if not value:
            return queryset
        # Only the current PCR version is checked, archived versions are ignored
        return queryset.filter(
            Exists(
                PCR.objects.filter(
                    meta_project=OuterRef("meta_project"),
                    status__in=value,
                )
            )
            | Exists(
                OLD_PCR.objects.filter(
                    meta_project=OuterRef("meta_project"),
                    status__in=value,
                )
            )
            | Exists(
                OLD_IndividualPCR.objects.filter(
                    project__meta_project=OuterRef("meta_project"),
                    status__in=value,
                )
            )
        )

    def filter_completed_only(self, queryset, name, value):
        if not value:
            return queryset
        meta_projects = completed_meta_projects()
        for option in value:
            if option == "Yes":
                return queryset.filter(meta_project__in=meta_projects)
            if option == "No":
                return queryset.exclude(meta_project__in=meta_projects)
        return queryset

    def filter_pcr_due_by_rules(self, queryset, name, value):
        if not value:
            return queryset
        for option in value:
            if option == "Yes":
                return queryset.pcr_required()
            if option == "No":
                return queryset.exclude(
                    id__in=queryset.pcr_required().values_list("id", flat=True)
                )
        return queryset

    def filter_pcr_due(self, queryset, name, value):
        if not value:
            return queryset
        query_filters = Q()
        for option in value:
            if option == "Yes":
                query_filters |= Q(meta_project__pcr_due=True)
            elif option == "No":
                query_filters |= Q(meta_project__pcr_due=False)
        if not query_filters:
            return queryset
        return queryset.filter(query_filters)

    def filter_ad_hoc_pcr(self, queryset, name, value):
        if not value:
            return queryset
        query_filters = Q()
        for option in value:
            if option == "Yes":
                query_filters |= Q(meta_project__ad_hoc_pcr=True)
            elif option == "No":
                query_filters |= Q(meta_project__ad_hoc_pcr=False)
        if not query_filters:
            return queryset
        return queryset.filter(query_filters)

    def filter_cooperating_agency_id(self, queryset, _name, value):
        if not value:
            return queryset

        agency_ids = [agency.id for agency in value]
        return queryset.filter(
            project_has_cooperating_agency_q(),
            agency_id__in=agency_ids,
        )

    class Meta:
        model = Project
        fields = [
            "country_id",
            "status_id",
            "submission_status_id",
            "sector_id",
            "subsectors",
            "project_type_id",
            "pcr_submission_date",
            "pcr_submission_year",
            "substance_type",
            "agency_id",
            "lead_agency_id",
            "cluster_id",
            "meeting_id",
            "date_received",
        ]
