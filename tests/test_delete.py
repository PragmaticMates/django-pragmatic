import pytest
from django.contrib.auth.models import AnonymousUser, Group, User
from django.contrib.messages import get_messages
from django.contrib.messages.storage.cookie import CookieStorage
from django.db.models.deletion import ProtectedError
from django.test import RequestFactory
from django.views.generic import DeleteView

from pragmatic.mixins import DeleteObjectMixin
from pragmatic.models import DeletedObject

pytestmark = pytest.mark.django_db


class GroupDeleteView(DeleteObjectMixin, DeleteView):
    model = Group
    success_url = '/success/'
    failure_url = '/failure/'


@pytest.fixture
def group():
    return Group.objects.create(name='Editors')


def send(group, method='post', view=GroupDeleteView, user=None):
    request = getattr(RequestFactory(), method)('/')
    request.user = user or AnonymousUser()
    request._messages = CookieStorage(request)
    response = view.as_view()(request, pk=group.pk)
    return response, [str(message) for message in get_messages(request)]


@pytest.mark.parametrize('method', ['post', 'delete'])
def test_object_is_deleted_tracked_and_announced_once(group, method, settings):
    settings.PRAGMATIC_TRACK_DELETED_OBJECTS = True
    user = User.objects.create(username='user')
    pk = group.pk

    response, messages = send(group, method, user=user)

    assert response.url == '/success/'
    assert messages == ['Object successfully deleted.']
    assert not Group.objects.exists()
    deleted = DeletedObject.objects.get()
    assert (deleted.object_id, deleted.object_str, deleted.user) == (pk, 'Editors', user)


def test_nothing_is_tracked_by_default(group):
    send(group)

    assert not DeletedObject.objects.exists()


def test_long_representation_is_shortened(group, settings, monkeypatch):
    settings.PRAGMATIC_TRACK_DELETED_OBJECTS = True
    monkeypatch.setattr(Group, '__str__', lambda self: 'x' * 500)

    send(group)

    assert DeletedObject.objects.get().object_str == 'x' * 300


def test_protected_object_is_kept(group, monkeypatch):
    def protected(self):
        raise ProtectedError('protected', set())

    monkeypatch.setattr(Group, 'delete', protected)

    response, messages = send(group)

    assert response.url == '/failure/'
    assert messages == [str(GroupDeleteView.message_error)]
    assert Group.objects.exists()


def test_overridden_delete_and_form_valid_are_called_once(group):
    calls = []

    class CustomDeleteView(GroupDeleteView):
        def form_valid(self, form):
            calls.append('form_valid')
            return super().form_valid(form)

        def delete(self, request, *args, **kwargs):
            calls.append('delete')
            return super().delete(request, *args, **kwargs)

    send(group, view=CustomDeleteView)

    assert calls == ['form_valid', 'delete']


def test_success_url_may_use_the_deleted_object(group):
    pk = group.pk

    class ObjectUrlDeleteView(GroupDeleteView):
        def get_success_url(self):
            return f'/groups/{self.object.pk}/'

    assert send(group, view=ObjectUrlDeleteView)[0].url == f'/groups/{pk}/'
