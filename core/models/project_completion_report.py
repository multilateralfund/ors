import os
import shutil
from decimal import Decimal

from django.db import models
from django.db import transaction
from django.apps import apps
from django.conf import settings
from django.utils.functional import cached_property

from core.models.agency import Agency
from core.models.project import MetaProject
from core.models.meeting import Decision
from core.models.substance import Substance
from core.models.utils import get_protected_storage

# pylint: disable=no-member,too-many-lines

PCR_RELATED_MODELS = [
    "PCRProject",
    "PCRAdditionalComment",
    "PCRGenderMainstreaming",
    "PCROverallAssessmentHighlight",
    "PCRSustainableDevelopmentGoal",
    "PCRSupportingEvidence",
    "PCRDelayCause",
    "PCRLearnedLesson",
]

PCR_PROJECT_RELATED_MODELS = [
    "PCRProjectAlternativeTechnology",
    "PCRProjectEnterprise",
    "PCRProjectEquipment",
]


def _get_new_file_path(original_file_name, new_project_id):
    # Generate a new file path for the duplicated file
    base_dir, file_name = os.path.split(original_file_name)
    new_file_name = f"{file_name}_{new_project_id}"
    return os.path.join(base_dir, new_file_name)


class PCRManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(latest_pcr__isnull=True)

    def really_all(self):
        return super().get_queryset()


def get_mya_date_completion(dates):
    """The latest of the dates of completion, None if none is filled in"""
    return max((value for value in dates if value), default=None)


class PCR(models.Model):
    """
    The PCR should give information specific to one metacode, but this model contains
    information specific to one project of that metacode.
    """

    class FinancialFiguresStatus(models.TextChoices):
        PROVISIONAL = "Provisional", "Provisional"
        FINAL = "Final", "Final"

    class ProjectGoalAchieved(models.TextChoices):
        YES = "Yes", "Yes"
        NO = "No", "No"
        NA = "N/A", "N/A"

    class Rating(models.TextChoices):
        HIGHLY_SATISFACTORY = "Highly satisfactory", "Highly satisfactory"
        SATISFACTORY_PLANNED = "Satisfactory as planned", "Satisfactory as planned"
        SATISFACTORY_NOT_PLANNED = (
            "Satisfactory but not as planned",
            "Satisfactory but not as planned",
        )
        UNSATISFACTORY = "Unsatisfactory", "Unsatisfactory"
        OTHER = "Other, please specify", "Other, please specify"

    class CompletedBy(models.TextChoices):
        LEAD_AGENCY = "Lead Agency", "Lead Agency"
        COOPERATING_AGENCY = "Cooperating Agency", "Cooperating Agency"
        NATIONAL_COORDINATING_AGENCY = (
            "National coordinating agency/NOU",
            "National coordinating agency/NOU",
        )
        LOCAL_EXECUTING_AGENCY = "Local executing agency", "Local executing agency"
        OTHER = "Other", "Other"

    class Status(models.TextChoices):
        # Version 1, worked on by the lead agency, until it is first submitted
        DRAFT = "Draft", "Draft"
        # Version 2 or 3, sent back to the lead agency for revision
        REVISION = "Revision", "Revision"
        # Version 2 or 3, with the Secretariat, locked for the lead agency
        SUBMITTED = "Submitted", "Submitted"
        # Version 3, locked
        ENDORSED = "Endorsed", "Endorsed"

    meta_project = models.ForeignKey(
        "MetaProject", on_delete=models.PROTECT, related_name="pcrs"
    )
    version_created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        default=None,
        related_name="created_pcrs_version",
        help_text="User who created this PCR version",
    )
    version = models.IntegerField(default=1)
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text="Workflow status of the PCR",
    )
    latest_pcr = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="previous_versions",
    )
    decisions = models.ManyToManyField(
        Decision, related_name="pcrs", help_text="Executive Commitee meeting"
    )
    project_date_approved = models.DateField(
        null=True, blank=True, help_text="Date of approval of the project"
    )
    project_date_completion = models.DateField(
        null=True, blank=True, help_text="Date of completion of the project"
    )
    phase_out_ods_approved = models.DecimalField(
        max_digits=30,
        decimal_places=15,
        null=True,
        blank=True,
        help_text="ODP phase-out (Approved)",
    )
    phase_out_ods_actual = models.DecimalField(
        max_digits=30,
        decimal_places=15,
        null=True,
        blank=True,
        help_text="ODP phase out (Actual)",
    )
    phase_out_co2_eq_t_approved = models.DecimalField(
        max_digits=30,
        decimal_places=15,
        null=True,
        blank=True,
        help_text="HFCs PHASED-DOWN (CO2 eq-tonnes) (Approved)",
    )
    phase_out_co2_eq_t_actual = models.DecimalField(
        max_digits=30,
        decimal_places=15,
        null=True,
        blank=True,
        help_text="HFCs PHASED-DOWN (CO2 eq-tonnes) (Actual)",
    )
    financial_figures_status = models.CharField(
        max_length=32,
        choices=FinancialFiguresStatus.choices,
        blank=True,
        null=True,
        help_text="Indicate whether the financial figures are provisional or final",
    )
    financial_figures_status_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="Explanations if needed ( sub-section of row above)",
    )
    addresses = models.TextField(
        null=True,
        blank=True,
        help_text="Address(es) of enterprise(s) and project site(s), if applicable.",
    )
    project_goal_achieved = models.CharField(
        max_length=16,
        blank=True,
        null=True,
        choices=ProjectGoalAchieved.choices,
        help_text="Indicate whether the financial figures are provisional or final",
    )
    project_goal_achieved_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="If project goal achieved is No, this field provides a brief explanation",
    )
    rating = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        choices=Rating.choices,
    )
    rating_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="Please explain your rating ( sub-section of row above) ",
    )
    rating_explanation_other = models.TextField(
        null=True,
        blank=True,
        help_text="Should be filled if rating has the value 'Other, please specify' ",
    )
    completed_by = models.CharField(
        max_length=64,
        choices=CompletedBy.choices,
        blank=True,
        null=True,
        help_text="Completion report done by...",
    )
    completed_by_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of the completion report",
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    submission_date = models.DateField(
        null=True, blank=True, help_text="Initial submission date (version 1)"
    )
    revised_submission_date = models.DateField(
        null=True,
        blank=True,
        help_text="Latest resubmission date, after the PCR was sent back for revision",
    )
    approval_date = models.DateField(
        null=True, blank=True, help_text="Latest endorsement date (version 3)"
    )
    impact_indicators = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Actual values of the Impact indicators of the PCR projects, built "
            "when the PCR is created (see core.api.pcr_impact_indicators)"
        ),
    )
    objects = PCRManager()

    def __str__(self):
        return self.meta_project.umbrella_code

    @property
    def is_editable(self):
        """Archived versions and the endorsed version are locked"""
        return self.latest_pcr_id is None and self.status != self.Status.ENDORSED

    @property
    def is_locked(self):
        """The lead agency can't work on the PCR while it is submitted or endorsed"""
        return self.status in [self.Status.SUBMITTED, self.Status.ENDORSED]

    @cached_property
    def total_funds_approved(self):
        """Total MLF funding approved"""
        return sum(
            (
                pcr_project.funds_approved or 0
                for pcr_project in self.pcr_projects.all()
            ),
            0,
        )

    @cached_property
    def total_funds_disbursed(self):
        """Total MLF funding disbursed"""
        return sum(
            (
                pcr_project.funds_disbursed or 0
                for pcr_project in self.pcr_projects.all()
            ),
            0,
        )

    @cached_property
    def total_funds_returned(self):
        """Total project (metacode) MLF funding returned"""
        result = sum(
            (
                pcr_project.funds_returned or 0
                for pcr_project in self.pcr_projects.all()
            ),
            0,
        )
        return result

    class Meta:
        verbose_name_plural = "PCR"

    def update_mya_date_completion(self):
        """
        For an MYA, the date of completion of the project is the latest actual
        date of completion of its projects (prefilled from the APR, editable in
        the PCR), so it is recomputed each time they are saved. Kept as it is if
        no project has an actual date of completion yet. Individual projects keep
        the date of completion of the project.
        """
        if self.meta_project.type != MetaProject.MetaProjectType.MYA:
            return
        date_completion = get_mya_date_completion(
            self.pcr_projects.values_list("actual_date_of_completion", flat=True)
        )
        if date_completion and date_completion != self.project_date_completion:
            self.project_date_completion = date_completion
            self.save(update_fields=["project_date_completion"])

    def copy_pcr(self):
        with transaction.atomic():
            new_pcr = PCR.objects.get(pk=self.pk)
            new_pcr.pk = None
            new_pcr.save()

            new_pcr.decisions.set(self.decisions.all())

            for model_name in PCR_RELATED_MODELS:
                model_class = apps.get_model("core", model_name)
                items = model_class.objects.filter(pcr=self)
                for item in items:
                    item.make_copy(new_pcr)

            new_pcr.save()
            return new_pcr

    def increase_version(self, user):
        """
        Archive a copy of the current version, with its current status, and
        increase the version of the PCR.
        """
        archived_pcr = self.copy_pcr()
        archived_pcr.latest_pcr = self
        archived_pcr.save()

        self.version += 1
        self.version_created_by = user
        self.save()


class PCRHistory(models.Model):
    class LockAction(models.TextChoices):
        LOCKED = "Locked", "Locked"
        UNLOCKED = "Unlocked", "Unlocked"

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Creation date",
    )

    pcr = models.ForeignKey(
        "PCR",
        on_delete=models.CASCADE,
        related_name="pcr_history",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_pcrs",
        help_text="User who updated the PCR",
    )

    description = models.TextField(blank=True)

    lock_action = models.CharField(
        max_length=16,
        choices=LockAction.choices,
        null=True,
        blank=True,
        help_text="Set if the event locked or unlocked the PCR for the lead agency",
    )

    status = models.CharField(
        max_length=16,
        choices=PCR.Status.choices,
        null=True,
        blank=True,
        help_text="PCR status after the event",
    )

    version = models.IntegerField(
        null=True,
        blank=True,
        help_text="PCR version after the event",
    )

    class Meta:
        verbose_name_plural = "PCR history"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.pcr} - {self.description}"


class PCRProject(models.Model):
    """
    Holds PCR information that is specific to a single project.
    The PCR should give information specific to one metacode, but this model contains
    information specific to one project of that metacode.
    """

    pcr = models.ForeignKey(
        "PCR", on_delete=models.PROTECT, related_name="pcr_projects"
    )
    project = models.ForeignKey(
        "Project", on_delete=models.PROTECT, related_name="pcr_projects"
    )
    funds_disbursed = models.DecimalField(
        max_digits=30,
        decimal_places=15,
        null=True,
        blank=True,
        help_text="Funds disbursed entered in the PCR summary of key data.",
    )
    planned_date_of_completion = models.DateField(
        null=True,
        blank=True,
        help_text=(
            "Not used anymore, the planned date of completion is the project's "
            "date of completion. Kept for the dates entered before."
        ),
    )
    actual_date_of_completion = models.DateField(
        null=True,
        blank=True,
        help_text=(
            "Prefilled from the latest endorsed APR of the project when the PCR "
            "is created, can be changed in the PCR"
        ),
    )
    alternative_technologies_not_applicable = models.BooleanField(
        default=False,
        help_text="Alternative technologies marked as N/A, no rows are required",
    )
    enterprises_not_applicable = models.BooleanField(
        default=False, help_text="Enterprises marked as N/A, no rows are required"
    )
    equipments_not_applicable = models.BooleanField(
        default=False, help_text="Equipment marked as N/A, no rows are required"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR projects"

    def __str__(self):
        return f"{self.pcr.meta_project.umbrella_code}"

    @cached_property
    def funds_approved(self):
        """
        MLF funding approved
        """
        return Decimal(self.project.total_fund or 0)

    @cached_property
    def funds_returned(self):
        """
        MLF funding returned
        """
        return self.funds_approved - (self.funds_disbursed or 0)

    def make_copy(self, new_pcr):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.project = self.project
        new_item.save()
        for model_name in PCR_PROJECT_RELATED_MODELS:
            model_class = apps.get_model("core", model_name)
            items = model_class.objects.filter(pcr_project=self)
            for item in items:
                item.make_copy(new_item)

        return new_item


class PCRProjectAlternativeTechnology(models.Model):
    pcr_project = models.ForeignKey(
        "PCRProject", on_delete=models.CASCADE, related_name="alternative_technologies"
    )
    substance_from = models.ForeignKey(
        Substance,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    substance_to = models.ForeignKey(
        Substance,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR project alternative technologies"

    def __str__(self):
        return f"{self.pcr_project} - {self.substance_from} to {self.substance_to}"

    def make_copy(self, new_pcr_project: "PCRProject"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr_project = new_pcr_project
        new_item.substance_from = self.substance_from
        new_item.substance_to = self.substance_to
        new_item.save()
        return new_item


class PCRProjectEnterprise(models.Model):
    pcr_project = models.ForeignKey(
        "PCRProject", on_delete=models.CASCADE, related_name="enterprises"
    )
    name = models.CharField(max_length=255, blank=True)
    address = models.TextField(blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR project enterprises"

    def __str__(self):
        return f"{self.pcr_project} - {self.name}"

    def make_copy(self, new_pcr_project: "PCRProject"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr_project = new_pcr_project
        new_item.save()
        return new_item


class PCRProjectEquipment(models.Model):
    pcr_project = models.ForeignKey(
        "PCRProject", on_delete=models.CASCADE, related_name="equipments"
    )
    name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    disposal_type = models.PositiveSmallIntegerField(null=True, blank=True)
    disposal_date = models.DateField(null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR project equipment"

    def __str__(self):
        return f"{self.pcr_project} - {self.name}"

    def make_copy(self, new_pcr_project: "PCRProject"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr_project = new_pcr_project
        new_item.save()
        return new_item


class PCRAdditionalComment(models.Model):
    """
    As part of the submitter user information of the PCR, the user can input
    comments on behalf of multiple entities (Cooperating agencies/Enterprises/Consultants)
    """

    class Entity(models.TextChoices):
        LEAD_AGENCY = "Lead agency", "Lead agency"
        COOPERATING_AGENCY = "Cooperating agency", "Cooperating agency"
        GOVERNMENT_NOU = "Government/NOU", "Government/NOU"
        ENTERPRISES = "Enterprises", "Enterprises"
        CONSULTANTS = "Consultants", "Consultants"
        PROJECT_MANAGEMENT_OFFICERS = (
            "Project management officers in the Multilateral Fund Secretariat",
            "Project management officers in the Multilateral Fund Secretariat",
        )
        OTHER = "Other, please specify", "Other, please specify"

    pcr = models.ForeignKey(
        "PCR", on_delete=models.PROTECT, related_name="additional_comments"
    )
    entity = models.CharField(
        max_length=64,
        choices=Entity.choices,
        help_text="Indicate whether the financial figures are provisional or final",
    )
    comment = models.TextField(blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR additional comments"

    def __str__(self):
        return f"{self.pcr.meta_project.umbrella_code} - {self.entity}"

    def make_copy(self, new_pcr: "PCR"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.save()
        return new_item


class PCROverallAssessmentHighlight(models.Model):
    pcr = models.ForeignKey(
        "PCR", on_delete=models.PROTECT, related_name="overall_assessment_highlights"
    )
    agency = models.ForeignKey(Agency, on_delete=models.PROTECT)
    activity_title = models.TextField(
        blank=True, null=True, help_text="Type of activity"
    )
    planned_output = models.TextField(
        blank=True, null=True, help_text="Planned output(s)"
    )
    actual_activity_output = models.TextField(
        blank=True, null=True, help_text="Actual activity output(s)"
    )
    additional_remarks = models.TextField(
        blank=True, null=True, help_text="Additional remarks"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR overall assessment highlights"

    def __str__(self):
        return f"{self.pcr} - {self.activity_title}"

    def make_copy(self, new_pcr):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.agency = self.agency
        new_item.save()
        return new_item


class PCRDelayClusterManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(obsolete=False)

    def really_all(self):
        return super().get_queryset()


class PCRDelayCluster(models.Model):
    name = models.CharField(max_length=256)
    sort_order = models.FloatField(null=True, blank=True)
    obsolete = models.BooleanField(default=False)

    objects = PCRDelayClusterManager()

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "PCR delay cluster options"


class PCRRootCausesOfDelayManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(obsolete=False)

    def really_all(self):
        return super().get_queryset()


class PCRRootCausesOfDelay(models.Model):
    name = models.CharField(max_length=256)
    sort_order = models.FloatField(null=True, blank=True)
    obsolete = models.BooleanField(default=False)

    objects = PCRRootCausesOfDelayManager()

    class Meta:
        verbose_name_plural = "PCR root causes of delay"

    def __str__(self):
        return self.name


class PCRDelayCause(models.Model):
    pcr = models.ForeignKey(PCR, on_delete=models.PROTECT, related_name="delay_causes")
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="delay_causes"
    )
    delay_cluster = models.ForeignKey(
        PCRDelayCluster,
        on_delete=models.PROTECT,
        related_name="delay_causes",
        null=True,
        blank=True,
    )
    root_causes_of_delay = models.ManyToManyField(
        "PCRRootCausesOfDelay",
        through="PCRDelayCauseRootCause",
        related_name="delay_causes",
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.pcr.meta_project.umbrella_code} - {self.delay_cluster}"

    class Meta:
        verbose_name_plural = "PCR delay causes"

    def make_copy(self, new_pcr: "PCR"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.agency = self.agency
        new_item.delay_cluster = self.delay_cluster
        new_item.save()

        for root_cause in self.pcrdelaycauserootcause_set.all():
            root_cause.make_copy(new_item)

        return new_item


class PCRDelayCauseRootCause(models.Model):
    delay_cause = models.ForeignKey(PCRDelayCause, on_delete=models.CASCADE)
    root_cause = models.ForeignKey(PCRRootCausesOfDelay, on_delete=models.PROTECT)
    description_roots_causes_of_delay = models.TextField(
        blank=True,
        null=True,
        help_text="Description of the roots causes of delay",
    )
    action_taken = models.TextField(blank=True, null=True, help_text="Action taken")
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR delay cause root causes"

    def __str__(self):
        return f"{self.delay_cause} - {self.root_cause}"

    def make_copy(self, delay_cause: "PCRDelayCause"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.delay_cause = delay_cause
        new_item.root_cause = self.root_cause
        new_item.save()
        return new_item


class PCRLearnedLessonCategoryManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(obsolete=False)

    def really_all(self):
        return super().get_queryset()


class PCRLearnedLessonCategory(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)
    sort_order = models.FloatField(null=True, blank=True)
    obsolete = models.BooleanField()

    objects = PCRLearnedLessonCategoryManager()

    class Meta:
        verbose_name_plural = "PCR learned lesson categories"

    def __str__(self):
        return self.name


class PCRLearnedLesson(models.Model):
    pcr = models.ForeignKey(
        PCR, on_delete=models.PROTECT, related_name="learned_lessons"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="learned_lessons"
    )
    lessons = models.ManyToManyField(
        PCRLearnedLessonCategory,
        through="PCRLearnedLessonDescription",
        related_name="lessons",
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR learned lessons"

    def make_copy(self, new_pcr: "PCR"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.save()

        for lesson in self.pcrlearnedlessondescription_set.all():
            lesson.make_copy(new_item)

        return new_item


class PCRLearnedLessonDescription(models.Model):
    learned_lesson = models.ForeignKey(PCRLearnedLesson, on_delete=models.CASCADE)
    lesson = models.ForeignKey(PCRLearnedLessonCategory, on_delete=models.PROTECT)
    description = models.TextField(
        blank=True, null=True, help_text="Description of the lesson learned"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR learned lesson descriptions"

    def __str__(self):
        return f"{self.learned_lesson} - {self.lesson}"

    def make_copy(self, learned_lesson: "PCRLearnedLesson"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.learned_lesson = learned_lesson
        new_item.lesson = self.lesson
        new_item.save()
        return new_item


class PCRFutureProjectRecommendation(models.Model):
    pcr = models.ForeignKey(
        PCR, on_delete=models.PROTECT, related_name="future_project_recommendations"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="future_project_recommendations"
    )
    title = models.TextField(
        blank=True, null=True, help_text="Description of the causes of delay selected "
    )
    description = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "PCR Future Project Recommendations"

    def make_copy(self, new_pcr: "PCR"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.save()
        new_item.future_project_recommendations.set(self.future_project_recommendations)
        return new_item


class PCRGenderMainstreaming(models.Model):
    class ProjectPreparation(models.TextChoices):
        PROJECT_PREPARATION = "Project preparation", "Project preparation"
        PLANNING = "Planning/Formulation", "Planning/Formulation"
        IMPLEMENTATION = "Implementation", "Implementation"
        MONITORING_AND_REPORTING = (
            "Monitoring and Reporting",
            "Monitoring and Reporting",
        )

    class Prefilled(models.TextChoices):
        YES = "Yes", "Yes"
        NO = "No", "No"
        NOT_APPLICABLE = "Not applicable", "Not applicable"

    pcr = models.ForeignKey(
        PCR, on_delete=models.PROTECT, related_name="gender_mainstreamings"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="gender_mainstreamings"
    )
    project_preparation = models.CharField(
        max_length=32,
        choices=ProjectPreparation.choices,
        null=True,
        blank=True,
        help_text="",
    )
    prefilled = models.CharField(
        max_length=16,
        choices=Prefilled.choices,
        null=True,
        blank=True,
        help_text="Gender policy implemented",
    )
    qualitative_description = models.TextField(null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR gender mainstreamings"

    def make_copy(self, new_pcr):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.agency = self.agency
        new_item.save()
        return new_item


class PCRGoal(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)
    sort_order = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "PCR goals"

    def __str__(self):
        return self.name


class PCRSustainableDevelopmentGoal(models.Model):
    pcr = models.ForeignKey(
        PCR, on_delete=models.PROTECT, related_name="sustainable_development_goals"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="sustainable_development_goals"
    )
    goals = models.ManyToManyField(
        PCRGoal,
        through="PCRSustainableDevelopmentGoalDescription",
        related_name="sustainable_development_goals",
    )
    sdg_applying = models.BooleanField(
        default=True,
        help_text="Did the project contribute to any Sustainable Development Goals (SDGs)?",
    )
    sdg_not_applying_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="Explanation if the project did not contribute to any SDGs",
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR sustainable development goals"

    def __str__(self):
        return f"{self.pcr.meta_project.umbrella_code} - {self.agency.name}"

    def make_copy(self, new_pcr: "PCR"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.agency = self.agency

        descriptions = PCRSustainableDevelopmentGoalDescription.objects.filter(sgr=self)

        new_item.save()

        for desc in descriptions:
            desc.make_copy(new_item)

        new_item.save()
        return new_item


class PCRSustainableDevelopmentGoalDescription(models.Model):
    goal = models.ForeignKey(PCRGoal, on_delete=models.PROTECT)
    sgr = models.ForeignKey(PCRSustainableDevelopmentGoal, on_delete=models.PROTECT)
    description = models.TextField(null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    def make_copy(self, sgr: "PCRSustainableDevelopmentGoal"):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.goal = self.goal
        new_item.sgr = sgr
        new_item.save()
        return new_item


class PCRSupportingEvidenceSection(models.Model):
    code = models.CharField(max_length=10, blank=True, null=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    sort_order = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "PCR supporting evidence sections"

    def __str__(self):
        return self.name


class PCRSupportingEvidence(models.Model):
    pcr = models.ForeignKey(
        PCR, on_delete=models.PROTECT, related_name="supporting_evidences"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.PROTECT, related_name="supporting_evidences"
    )
    section = models.ForeignKey(
        PCRSupportingEvidenceSection,
        on_delete=models.PROTECT,
        related_name="supporting_evidences",
        null=True,
        blank=True,
    )
    file = models.FileField(
        storage=get_protected_storage,
        upload_to="pcr_files/",
    )
    filename = models.CharField(max_length=100, null=True, blank=True)
    link = models.URLField(blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR supporting evidences"

    def make_copy(self, new_pcr):
        new_item = self.__class__.objects.get(pk=self.pk)
        new_item.pk = None
        new_item.pcr = new_pcr
        new_item.agency = self.agency
        new_item.section = self.section
        new_item.file = ""
        new_item.save()

        if not self.file:
            return new_item

        original_file_path = self.file.name
        new_file_path = _get_new_file_path(original_file_path, new_item.id)
        storage = get_protected_storage()
        with storage.open(original_file_path, "rb") as original_file:
            with storage.open(new_file_path, "wb") as new_file:
                shutil.copyfileobj(original_file, new_file)
        new_item.file.name = new_file_path

        new_item.save()
        return new_item


class OLD_PCR(models.Model):
    """
    Legacy PCR, developed outside the platform. Groups the old PCR data (activities,
    delay explanations, learned lessons) of a meta project.
    """

    meta_project = models.OneToOneField(
        MetaProject, on_delete=models.CASCADE, related_name="old_pcr"
    )
    status = models.CharField(
        max_length=32,
        choices=PCR.Status.choices,
        default=PCR.Status.ENDORSED,
        help_text="Workflow status of the PCR",
    )
    submission_date = models.DateField(
        null=True, blank=True, help_text="Initial submission date"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "OLD PCR"
        verbose_name_plural = "OLD PCRs"

    def __str__(self):
        return f"OLD PCR {self.meta_project}"


class OLD_DelayCategory(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)
    sort_order = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "OLD Delay categories"

    def __str__(self):
        return self.name


class OLD_PCRDelayExplanation(models.Model):
    old_pcr = models.ForeignKey(
        OLD_PCR,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="delay_explanations",
    )
    meta_project = models.ForeignKey(MetaProject, on_delete=models.CASCADE)
    agency = models.ForeignKey(Agency, on_delete=models.CASCADE)
    category = models.ForeignKey(OLD_DelayCategory, on_delete=models.CASCADE)
    delay_cause = models.TextField(blank=True, null=True)
    measures_to_overcome = models.TextField(blank=True, null=True)
    source_file = models.CharField(max_length=255, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "OLD PCR Delay categories"


class OLD_LearnedLessonCategory(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)
    sort_order = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "OLD Learned lesson categories"

    def __str__(self):
        return self.name


class OLD_PCRLearnedLessons(models.Model):
    old_pcr = models.ForeignKey(
        OLD_PCR,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="learned_lessons",
    )
    meta_project = models.ForeignKey(MetaProject, on_delete=models.CASCADE)
    agency = models.ForeignKey(Agency, on_delete=models.CASCADE)
    category = models.ForeignKey(OLD_LearnedLessonCategory, on_delete=models.CASCADE)
    description = models.TextField(blank=True, null=True)
    source_file = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name_plural = "OLD PCR Learned lessons"


class OLD_PCRSector(models.Model):
    class PCRSectorType(models.TextChoices):
        INVESTMENT = "1", "Investment"
        NONINVESTMENT = "2", "Non-investment"

    name = models.CharField(max_length=255, blank=True, null=True)
    sector_type = models.CharField(
        max_length=255, choices=PCRSectorType.choices, blank=True, null=True
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "OLD PCR Sector"


class OLD_PCRActivity(models.Model):
    """
    This is the old model used in the initial data import. TBD if the information from here
    will be migrated to PCROverallAssessmentHighlight
    """

    old_pcr = models.ForeignKey(
        OLD_PCR,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="activities",
    )
    meta_project = models.ForeignKey(MetaProject, on_delete=models.CASCADE)
    sector = models.ForeignKey(OLD_PCRSector, on_delete=models.CASCADE)
    type_of_activity = models.TextField(blank=True, null=True)
    planned_output = models.TextField(blank=True, null=True)
    actual_activity_output = models.TextField(blank=True, null=True)
    evaluation = models.IntegerField(blank=True, null=True)
    explanation = models.TextField(blank=True, null=True)
    source_file = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name_plural = "OLD PCR activities"


class OLD_PCRSupportingEvidence(models.Model):
    """
    Legacy PCR report files (pdf), imported from the old PCR platform.
    """

    old_pcr = models.ForeignKey(
        OLD_PCR, on_delete=models.CASCADE, related_name="supporting_evidences"
    )
    file = models.FileField(
        storage=get_protected_storage,
        upload_to="old_pcr_files/",
    )
    filename = models.CharField(max_length=100, null=True, blank=True)
    source_file = models.CharField(max_length=255, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "OLD PCR supporting evidences"

    def __str__(self):
        return self.filename or ""


class OLD_IndividualPCR(models.Model):
    """
    Legacy PCR of an individual project, developed outside the platform.
    Unlike OLD_PCR, it is linked to a project, not to a meta project.
    """

    project = models.OneToOneField(
        "Project", on_delete=models.CASCADE, related_name="old_individual_pcr"
    )
    status = models.CharField(
        max_length=32,
        choices=PCR.Status.choices,
        default=PCR.Status.ENDORSED,
        help_text="Workflow status of the PCR",
    )
    submission_date = models.DateField(
        null=True, blank=True, help_text="Initial submission date"
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "OLD Individual PCR"
        verbose_name_plural = "OLD Individual PCRs"

    def __str__(self):
        return f"OLD Individual PCR {self.project.legacy_code or self.project.code}"


class OLD_IndividualPCRLearnedLesson(models.Model):
    """
    Agency lessons learned of a legacy individual PCR.
    """

    old_individual_pcr = models.ForeignKey(
        OLD_IndividualPCR, on_delete=models.CASCADE, related_name="learned_lessons"
    )
    description = models.TextField(blank=True, null=True)
    report_filename = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="The PCR report (pdf) the lessons were taken from",
    )
    source_file = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name_plural = "OLD Individual PCR Learned lessons"


class OLD_IndividualPCRSupportingEvidence(models.Model):
    """
    Legacy individual PCR files (report pdfs and additional documents), imported
    from the old PCR platform.
    """

    class DocumentType(models.TextChoices):
        REPORT = "report", "PCR report"
        ADDITIONAL_DOCUMENT = "additional_document", "Additional document"

    old_individual_pcr = models.ForeignKey(
        OLD_IndividualPCR,
        on_delete=models.CASCADE,
        related_name="supporting_evidences",
    )
    document_type = models.CharField(
        max_length=32,
        choices=DocumentType.choices,
        default=DocumentType.REPORT,
    )
    file = models.FileField(
        storage=get_protected_storage,
        upload_to="old_individual_pcr_files/",
    )
    filename = models.CharField(max_length=255, null=True, blank=True)
    source_file = models.CharField(max_length=255, blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "OLD Individual PCR supporting evidences"

    def __str__(self):
        return self.filename or ""


class PCRExport(models.Model):
    """
    A PCR bulk export, generated in the background (it can contain hundreds of PCRs
    and legacy PDFs). The PCRs are selected when the export is requested, with the
    filters and the permissions of the user.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    class OutputFormat(models.TextChoices):
        PDF = "pdf", "PDF"
        DOCX = "docx", "Word"
        XLSX = "xlsx", "Excel"

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pcr_exports"
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    output_format = models.CharField(max_length=8, choices=OutputFormat.choices)
    sections = models.JSONField(default=list, help_text="The exported PCR sections")
    meta_project_ids = models.JSONField(
        default=list, help_text="The meta projects of the exported PCRs, in order"
    )
    file = models.FileField(
        storage=get_protected_storage,
        upload_to="pcr_exports/",
        null=True,
        blank=True,
    )
    filename = models.CharField(max_length=255, blank=True)
    error = models.TextField(blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "PCR exports"

    def __str__(self):
        return f"PCR export {self.id} ({self.status})"

    def delete(self, *args, **kwargs):
        if self.file:
            self.file.delete(save=False)
        return super().delete(*args, **kwargs)
