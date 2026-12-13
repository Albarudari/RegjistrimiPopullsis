from django.conf import settings
from django.db import models
from django.utils import timezone


# ktu ruhen mesazhet qe i qojn njerzit prej faqes Help
class HelpRequest(models.Model):
    OPEN = "open"
    ANSWERED = "answered"
    CLOSED = "closed"
    SPAM = "spam"
    STATUSES = [
        (OPEN, "Open"),
        (ANSWERED, "Answered"),
        (CLOSED, "Closed"),
        (SPAM, "Spam"),
    ]

    # per qka ka problem personi
    TOPICS = [
        ("login", "I can't log in"),
        ("signup", "Problem creating an account"),
        ("registration", "Problem registering my household"),
        ("other", "Something else"),
    ]

    name = models.CharField(max_length=150)
    email = models.EmailField()
    topic = models.CharField(max_length=20, choices=TOPICS)
    message = models.TextField(max_length=2000)
    status = models.CharField(max_length=20, choices=STATUSES, default=OPEN)

    # nese e ka qu dikush i loguar e lidhim me llogarin, perndryshe mbetet bosh
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_requests",
    )

    # kush e ka marr me punu edhe kur
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_taken",
    )
    taken_at = models.DateTimeField(null=True, blank=True)

    # kush e ka kry
    answered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_answered",
    )
    answered_at = models.DateTimeField(null=True, blank=True)

    # kur e ka qu admini te supervizori per ndihm
    escalated_at = models.DateTimeField(null=True, blank=True)

    # kush e ka shenu si spam
    spam_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="help_spam",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # ma te rejat nalt
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.get_topic_display()}"

    def state(self):
        # qka shihet ne faqe: "open" i ndajm ne 3 sipas a e ka marr dikush
        if self.status == self.OPEN:
            if self.escalated_at:
                return "escalated"
            if self.assigned_to_id:
                return "taken"
        return self.status

    def state_label(self):
        labels = {
            "open": "Open",
            "taken": "In progress",
            "escalated": "With supervisor",
            "answered": "Answered",
            "closed": "Closed",
            "spam": "Spam",
        }
        return labels[self.state()]


# nje rrumbullakim i regjistrimit, qytetaret dergojne formen veq mes ketyre datave
class CensusPeriod(models.Model):
    start_date = models.DateField()
    end_date = models.DateField()

    # bosh, perveq kur supervizori kryesor e mbyll para kohe
    closed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # ma e reja nalt
        ordering = ["-start_date"]

    def __str__(self):
        return f"Census {self.start_date.year}"

    def status(self):
        # open = sot mes datave, upcoming = fillon ma vone, ended = mbaroi ose u mbyll
        today = timezone.localdate()
        if self.closed_at or self.end_date < today:
            return "ended"
        if self.start_date > today:
            return "upcoming"
        return "open"

    def status_label(self):
        labels = {
            "open": "Open",
            "upcoming": "Starts soon",
            "ended": "Ended",
        }
        return labels[self.status()]

    def is_open(self):
        return self.status() == "open"
    
    def length_days(self):
        # sa dite zgjat, BASHK ME DITEN E FUNDIT
        return (self.end_date - self.start_date).days + 1





    # nje llogari e shenume nga ekipi qe ta kontrolloje supervizori
class Flag(models.Model):
    REASONS = [
        ("info", "Wrong information"),
        ("duplicate", "Possible duplicate"),
        ("eligible", "Not eligible"),
        ("suspicious", "Suspicious activity"),
        ("other", "Other"),
    ]

    # qka u bo kur u mbyll, "none" = s'ka pas problem
    OUTCOMES = [
        ("none", "No problem found"),
        ("corrected", "Information corrected"),
        ("removed", "Removed from the census"),
        ("duplicate", "Duplicate account deactivated"),
        ("deactivated", "Account deactivated"),
        ("other", "Something else"),
    ]

    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="flags",
    )
    flagged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="flags_raised",
    )
    reason = models.CharField(max_length=20, choices=REASONS)
    description = models.TextField(max_length=3000)

    # prej ku erdhi: faqja Citizens ose nje help request
    source = models.CharField(max_length=100, blank=True)
    help_request = models.ForeignKey(
        HelpRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flags",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # mbushen kur supervizori e mbyll me raport
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flags_resolved",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    outcome = models.CharField(max_length=20, choices=OUTCOMES, blank=True)
    report = models.TextField(max_length=3000, blank=True)

    class Meta:
        # ma i vjetri nalt, qe mos me pritu shume
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.account} - {self.get_reason_display()}"

    def status(self):
        if self.resolved_at is None:
            return "waiting"
        if self.outcome == "none":
            return "cleared"
        return "action"

    def status_label(self):
        labels = {
            "waiting": "Waiting",
            "cleared": "Cleared",
            "action": "Action taken",
        }
        return labels[self.status()]
    


    # historia e ndryshimeve te ekipit ne nje llogari
class ChangeLog(models.Model):
    EDIT = "edit"
    STATUS = "status"
    ROLE = "role"
    BLOCK = "block"
    KINDS = [
        (EDIT, "Edit"),
        (STATUS, "Account status"),
        (ROLE, "Role"),
        (BLOCK, "Help requests"),
    ]

    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="changes",
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="changes_made",
    )
    kind = models.CharField(max_length=10, choices=KINDS)
    # p.sh. "Email", "Role"
    field = models.CharField(max_length=60)
    before = models.CharField(max_length=255, blank=True)
    after = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.account} - {self.field}"


# emailat qe nuk munen me qu help requests
class BlockedEmail(models.Model):
    email = models.EmailField(unique=True)
    blocked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="emails_blocked",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email