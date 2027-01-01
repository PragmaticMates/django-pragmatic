from unittest import mock

import django_filters
import pytest
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache

from pragmatic.filters import SliderFilter
from pragmatic.models import DeletedObject

SEGMENT = 'pragmatic.DeletedObject.object_id'


def define_filterset():
    class DeletedObjectFilter(django_filters.FilterSet):
        object_id = SliderFilter(has_range=True, segment=SEGMENT, count=4)

        class Meta:
            model = DeletedObject
            fields = ['object_id']

    return DeletedObjectFilter


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def deleted_objects(db):
    content_type = ContentType.objects.get_for_model(DeletedObject)
    for object_id in (1, 2, 3, 10):
        DeletedObject.objects.create(content_type=content_type, object_id=object_id, object_str=str(object_id))


def widget_attrs(filterset_class):
    return filterset_class().form.fields['object_id'].widget.attrs


def test_defining_a_filterset_needs_neither_the_cache_nor_the_database():
    # no db fixture: a query would fail, and so would any cache access
    with mock.patch('pragmatic.filters.cache') as patched_cache:
        define_filterset()

    assert patched_cache.mock_calls == []


def test_the_form_gets_the_range_of_the_data(deleted_objects):
    attrs = widget_attrs(define_filterset())

    assert attrs['data-slider-min'] == 1
    assert attrs['data-slider-max'] == 10
    assert 'data-slider-rangeHighlights' in attrs


def test_later_forms_read_the_range_from_the_cache(deleted_objects, django_assert_num_queries):
    filterset_class = define_filterset()
    widget_attrs(filterset_class)

    with django_assert_num_queries(0):
        attrs = widget_attrs(filterset_class)

    assert attrs['data-slider-max'] == 10


def test_the_range_follows_the_cache_instead_of_the_first_request(deleted_objects):
    filterset_class = define_filterset()
    widget_attrs(filterset_class)

    DeletedObject.objects.filter(object_id=10).update(object_id=50)
    cache.clear()

    assert widget_attrs(filterset_class)['data-slider-max'] == 50


def test_while_another_request_computes_the_segments_the_slider_goes_without_them(
    deleted_objects, django_assert_num_queries
):
    details = SliderFilter(segment=SEGMENT, count=4).get_segment_details(SEGMENT)
    cache.add(details['cache_key'] + '_lock', True, version=details['cache_version'])

    with django_assert_num_queries(0):
        attrs = widget_attrs(define_filterset())

    # the declared range, without the distribution of the data
    assert 'data-slider-rangeHighlights' not in attrs
    assert attrs['data-slider-max'] == '100'


def test_the_lock_is_released_once_the_segments_are_computed(deleted_objects):
    widget_attrs(define_filterset())
    details = SliderFilter(segment=SEGMENT, count=4).get_segment_details(SEGMENT)

    assert cache.get(details['cache_key'] + '_lock', version=details['cache_version']) is None
