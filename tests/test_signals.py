import pytest
from django.dispatch import Signal

from pragmatic.signals import disable_signals, temporary_disconnect_signal


class Sender:
    pass


class Receivers:
    def __init__(self):
        self.signal = Signal()
        self.calls = []

        def first(**kwargs):
            self.calls.append('first')

        def second(**kwargs):
            self.calls.append('second')

        self.first, self.second = first, second
        self.signal.connect(first, sender=Sender)
        self.signal.connect(second, sender=Sender, dispatch_uid='second')

    def send(self):
        self.calls.clear()
        self.signal.send(Sender)
        return sorted(self.calls)


@pytest.fixture
def receivers():
    return Receivers()


def test_receiver_is_disconnected_only_inside_the_block(receivers):
    with temporary_disconnect_signal(signal=receivers.signal, receiver=receivers.first, sender=Sender):
        assert receivers.send() == ['second']

    assert receivers.send() == ['first', 'second']


def test_receiver_with_dispatch_uid(receivers):
    with temporary_disconnect_signal(receivers.signal, receivers.second, Sender, dispatch_uid='second'):
        assert receivers.send() == ['first']

    assert receivers.send() == ['first', 'second']


def test_unconnected_receiver_stays_unconnected(receivers):
    receivers.signal.disconnect(receivers.first, sender=Sender)

    with temporary_disconnect_signal(signal=receivers.signal, receiver=receivers.first, sender=Sender):
        pass

    assert receivers.send() == ['second']


@pytest.mark.parametrize('kwargs, called', [
    ({}, []),
    ({'enabled_receivers': ['first']}, ['first']),
    ({'disabled_receviers': ['first']}, ['second']),
])
def test_disable_signals(receivers, kwargs, called):
    with disable_signals(disabled_signals=[receivers.signal], **kwargs):
        assert receivers.send() == called

    assert receivers.send() == ['first', 'second']
