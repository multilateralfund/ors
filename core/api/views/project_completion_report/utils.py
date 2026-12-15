from django.db.models import Exists, OuterRef, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from core.models.meeting import Meeting
from core.models.project import MetaProject, Project
from core.models.project_completion_report import PCR


def filter_pcr_projects_permissions(user, queryset, prefix=""):
    """
    Filter a queryset of projects (or of objects related to a project, using
    `prefix`, e.g. "project__") to the projects the user can access in the PCR module.
    """
    if user.is_superuser:
        return queryset

    if user.has_perm("core.is_mlfs_user"):
        queryset = queryset.exclude(**{f"{prefix}submission_status__name": "Draft"})

    if not user.has_perm("core.can_view_production_projects"):
        queryset = queryset.filter(**{f"{prefix}production": False})

    if user.has_perm("core.can_view_all_agencies"):
        return queryset
    if user.has_perm("core.can_view_only_own_agency"):
        return queryset.filter(_pcr_agency_access_q(user.agency, prefix))

    return queryset.none()


def _pcr_agency_access_q(agency, prefix=""):
    """
    The agencies only see the meta projects they lead, with all their projects.
    The lead agency is set on the projects: a meta project is led by an agency if
    it is the lead agency of any of its projects. If no project of the meta
    project has a lead agency, the agencies of the projects have access instead.
    """
    if agency is None:
        return Q(pk__in=[])
    meta_project_ref = OuterRef(f"{prefix}meta_project_id")
    led_by_agency = Exists(
        Project.objects.filter(meta_project_id=meta_project_ref, lead_agency=agency)
    )
    has_lead_agency = Exists(
        Project.objects.filter(
            meta_project_id=meta_project_ref, lead_agency__isnull=False
        )
    )
    return led_by_agency | (Q(**{f"{prefix}agency": agency}) & ~has_lead_agency)


def get_pcr_accessible_meta_projects(user):
    """
    The meta projects with at least one project the user can access in the PCR module.
    """
    if user.is_superuser:
        return MetaProject.objects.all()
    projects = filter_pcr_projects_permissions(user, Project.objects.all())
    return MetaProject.objects.filter(
        Exists(projects.filter(meta_project=OuterRef("pk")))
    )


def filter_pcr_permissions(user, queryset, results_for_edit=False):
    """
    Filter a PCR queryset to the PCRs of the meta projects the user can access.
    For edit, the PCRs submitted to the Secretariat are locked for the agencies.
    """
    if user.is_superuser:
        return queryset

    queryset = queryset.filter(meta_project__in=get_pcr_accessible_meta_projects(user))

    if results_for_edit:
        if not user.has_perm("core.has_pcr_edit_access"):
            return queryset.none()
        if not user.has_perm("core.has_pcr_edit_submitted_access"):
            queryset = queryset.exclude(status=PCR.Status.SUBMITTED)

    return queryset


def get_latest_meeting_approval_period():
    """
    The period in which approved PCRs count as finalized in the most recent meeting:
    after the end of the previous meeting, up to the end of the most recent one
    (the latest meeting that already started).
    Returns (start, end), where `start` is exclusive and None if there is no previous
    meeting, or None if there is no meeting yet.
    """
    meetings = list(
        Meeting.objects.exclude(status=Meeting.MeetingStatus.CANCELLED)
        .filter(date__isnull=False, date__lte=timezone.now().date())
        .annotate(last_day=Coalesce("end_date", "date"))
        .order_by("-date")
        .values_list("last_day", flat=True)[:2]
    )
    if not meetings:
        return None
    start = meetings[1] if len(meetings) > 1 else None
    return start, meetings[0]
