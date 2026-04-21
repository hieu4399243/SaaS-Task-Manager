
import django_filters
from .models import Task


class TaskFilter(django_filters.FilterSet):
    status   = django_filters.MultipleChoiceFilter(choices=Task.STATUS_CHOICES)
    priority = django_filters.MultipleChoiceFilter(choices=Task.PRIORITY_CHOICES)
    assignee = django_filters.UUIDFilter(field_name="assignee__id")
    due_before  = django_filters.DateFilter(field_name="due_date", lookup_expr="lte")
    due_after   = django_filters.DateFilter(field_name="due_date", lookup_expr="gte")
    is_overdue  = django_filters.BooleanFilter(method="filter_overdue")
    board       = django_filters.UUIDFilter(field_name="board__id")
    label       = django_filters.UUIDFilter(field_name="labels__id")

    class Meta:
        model  = Task
        fields = ["status", "priority", "assignee", "board", "label"]

    def filter_overdue(self, queryset, name, value):
        from django.utils import timezone
        today = timezone.now().date()
        if value:
            return queryset.filter(due_date__lt=today).exclude(status__in=["done","cancelled"])
        return queryset

