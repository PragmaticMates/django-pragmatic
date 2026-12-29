import django_filters
import pytest
from django.contrib.auth.models import User
from django.http import QueryDict

from pragmatic.templatetags.pragmatic_tags import filtered_values

CHOICES = [('a', 'Label A'), ('b', 'Label B')]


class UserFilter(django_filters.FilterSet):
    plain = django_filters.ChoiceFilter(label='Plain', choices=CHOICES)
    called = django_filters.ChoiceFilter(label='Called', choices=lambda: CHOICES)
    number = django_filters.TypedChoiceFilter(label='Number', coerce=int, choices=[(1, 'One')])
    multiple = django_filters.MultipleChoiceFilter(label='Multiple', choices=lambda: CHOICES)

    class Meta:
        model = User
        fields = []


@pytest.mark.parametrize('query, name, value', [
    ('plain=a', 'plain', 'Label A'),
    ('called=a', 'called', 'Label A'),
    ('number=1', 'number', 'One'),
    ('multiple=a&multiple=b', 'multiple', 'Label A, Label B'),
])
def test_filtered_values_show_labels_of_choices(query, name, value):
    data = QueryDict(query)

    assert filtered_values(UserFilter(data, queryset=User.objects.none()), data)[name]['value'] == value
