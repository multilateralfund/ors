from collections import defaultdict

from django.core.management import BaseCommand
from django.db import transaction

from core.models.project import MetaProject, Project


class Command(BaseCommand):
    help = """
    Set the cluster of the meta projects without one, from their projects.
    The cluster is set only if all the projects (with a cluster) of the meta
    project have the same cluster; the others are listed, to be fixed manually.
    """

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only list the changes, without saving them",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        meta_projects = MetaProject.objects.filter(cluster__isnull=True)
        clusters = defaultdict(set)
        for meta_project_id, cluster_id, cluster_code in (
            Project.objects.filter(
                meta_project__in=meta_projects, cluster__isnull=False
            )
            .order_by()
            .values_list("meta_project_id", "cluster_id", "cluster__code")
            .distinct()
        ):
            clusters[meta_project_id].add((cluster_id, cluster_code))

        to_update = []
        no_projects = 0
        for meta_project in meta_projects.order_by("id"):
            meta_project_clusters = clusters.get(meta_project.id)
            label = f"{meta_project.id} {meta_project.umbrella_code or '-'}"
            if not meta_project_clusters:
                no_projects += 1
                continue
            if len(meta_project_clusters) > 1:
                codes = ", ".join(sorted(code for _, code in meta_project_clusters))
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipped {label}: projects in several clusters ({codes})"
                    )
                )
                continue
            cluster_id, cluster_code = next(iter(meta_project_clusters))
            meta_project.cluster_id = cluster_id
            to_update.append(meta_project)
            self.stdout.write(f"{label}: cluster set to {cluster_code}")

        if not dry_run:
            with transaction.atomic():
                MetaProject.objects.bulk_update(to_update, ["cluster"])

        self.stdout.write(
            self.style.SUCCESS(
                f"{'Would update' if dry_run else 'Updated'} {len(to_update)} "
                f"meta projects; {no_projects} without projects with a cluster "
                "were left unchanged"
            )
        )
