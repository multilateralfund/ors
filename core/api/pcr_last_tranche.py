"""
The check that the actual indicators of the last tranche of a meta project are
filled in. When a PCR is raised it is only a warning, the PCR can't be submitted
or endorsed until they are filled in.

The last tranche is made of the approved projects (not Closed or Transferred)
of the meta project with the highest tranche number. If no project has a tranche
(an individual meta project with its single project, or a MYA without tranche
data), all the approved projects are checked instead.

The indicators of a project are its actual fields (`ProjectSpecificFields` of
its cluster, type and sector), except:
- the boolean ones
- the ratios (`NOT_PREFILLED_FIELDS`), they are filled in the PCR
"""

from django.db.models import Q

from core.api.pcr_impact_indicators import BOOLEAN, NOT_PREFILLED_FIELDS
from core.models.project_metadata import ProjectField

LAST_TRANCHE_INDICATORS_WARNING = (
    "The actual impact indicators for the last tranche of the project are not "
    "filled in. The PCR can be raised, but it cannot be submitted until they "
    "are filled in."
)

EXCLUDED_PROJECT_STATUSES = ["Closed", "Transferred"]


def get_last_tranche_projects(meta_project):
    projects = list(
        meta_project.projects.for_pcr()
        .filter(submission_status__name="Approved")
        .exclude(status__name__in=EXCLUDED_PROJECT_STATUSES)
        .order_by("id")
    )
    tranches = [project.tranche for project in projects if project.tranche]
    if not tranches:
        return projects
    last_tranche = max(tranches)
    return [project for project in projects if project.tranche == last_tranche]


def _get_required_fields(project, cache):
    key = (project.cluster_id, project.project_type_id, project.sector_id)
    if key not in cache:
        # The obsolete mappings are still used by the legacy projects, the
        # filter through the relation doesn't apply the default manager
        cache[key] = list(
            ProjectField.objects.filter(
                project_specific_fields__cluster_id=project.cluster_id,
                project_specific_fields__type_id=project.project_type_id,
                project_specific_fields__sector_id=project.sector_id,
                is_actual=True,
                table="project",
            )
            .exclude(Q(data_type=BOOLEAN) | Q(read_field_name__in=NOT_PREFILLED_FIELDS))
            .distinct()
            .order_by("sort_order", "id")
        )
    return cache[key]


def get_last_tranche_missing_indicators(meta_project):
    """
    The projects of the last tranche that have actual indicators not filled in,
    with the missing indicators. Empty if a PCR can be raised.
    """
    fields_cache = {}
    result = []
    for project in get_last_tranche_projects(meta_project):
        missing = [
            {"field": field.read_field_name, "label": field.label}
            for field in _get_required_fields(project, fields_cache)
            if getattr(project, field.read_field_name, None) is None
        ]
        if missing:
            result.append(
                {
                    "id": project.id,
                    "code": project.code,
                    "title": project.title,
                    "tranche": project.tranche,
                    "missing_indicators": missing,
                }
            )
    return result


def get_last_tranche_warning(meta_project):
    """
    The warning data if the last tranche indicators of the meta project are not
    filled in, None otherwise.
    """
    projects = get_last_tranche_missing_indicators(meta_project)
    if not projects:
        return None
    return {
        "warning": LAST_TRANCHE_INDICATORS_WARNING,
        "last_tranche_projects": projects,
    }
