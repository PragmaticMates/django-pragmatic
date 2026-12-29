import datetime

from django import forms

from pragmatic.mixins import PickadayFormMixin


class DateForm(PickadayFormMixin, forms.Form):
    date = forms.DateField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fix_fields(self, *args, **kwargs)


def test_pickaday_converts_a_date():
    form = DateForm(initial={'date': datetime.date(2026, 1, 2)})

    assert form.fields['date'].widget.attrs['data-value'] == '02.01.2026'
