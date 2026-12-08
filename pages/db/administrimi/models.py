from django.conf import settings
from django.db import models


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
        # ma t'rejat nalt
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.get_topic_display()}"

    def state(self):
        # qka shihet n'faqe: "open" i ndajm n'3 sipas a e ka marr kush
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