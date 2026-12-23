"""Tests for OWNd.message.own_message.OWNMessage."""

from __future__ import annotations

import re

import pytest

from OWNd.message.own_exceptions import InvalidMessageError, InvalidSHAVersion
from OWNd.message.own_message import OWNMessage
from OWNd.message.own_message_regexp import MSG_RE_STATUS
from OWNd.message.own_signaling import OWNSignaling


#==============================================================================================
# Construction and validation
#==============================================================================================

class TestConstruction:

    def test_invalid_message_raises(self):
        with pytest.raises(InvalidMessageError) as exc_info:
            OWNMessage("garbage", legacy_behavior=False)
        assert exc_info.value.raw == "garbage"
        assert "Invalid OWn message: 'garbage'" in str(exc_info.value)

    @pytest.mark.parametrize("raw", ["", "*", "##", "*abc*def##"])
    def test_various_invalid_messages_raise(self, raw):
        with pytest.raises(InvalidMessageError):
            OWNMessage(raw, legacy_behavior=False)

    @pytest.mark.parametrize("raw", ["garbage", "", "*", "##", "*abc*def##"])
    def test_invalid_message_defaults_to_legacy_behavior(self, raw):
        m = OWNMessage(raw)
        assert m.is_valid is False
        assert str(m) == raw

    def test_repr_and_str_return_raw(self):
        m = OWNMessage("*1*2*0##")
        # NOTE: __repr__ returns the raw message, not a quoted literal.
        assert repr(m) == "*1*2*0##"
        assert str(m) == "*1*2*0##"

    def test_human_readable_log_returns_raw(self):
        # human_readable_log currently returns the raw message unchanged.
        m = OWNMessage("*1*999#1#2*0##")
        assert m.human_readable_log == "*1*999#1#2*0##"


class TestSignaling:

    @pytest.mark.parametrize(
        ("raw", "kind", "log", "nonce", "sha_version"),
        [
            ("*#*1##", "ack", "ACK.", None, None),
            ("*#*0##", "nack", "NACK.", None, None),
            ("*99*0##", "command_session", "Command session requested.", None, None),
            ("*99*1##", "event_session", "Event session requested.", None, None),
            ("*#123456##", "nonce", "Nonce challenge received: 123456.", "123456", None),
            ("*98*1##", "sha1", "SHA-1 challenge received.", None, "1"),
            ("*98*2##", "sha256", "SHA-256 challenge received.", None, "2"),
        ],
    )
    def test_parse_signaling(self, raw, kind, log, nonce, sha_version):
        message = OWNMessage.parse(raw)
        assert isinstance(message, OWNSignaling)
        assert message.is_valid is True
        assert str(message) == raw
        assert message.human_readable_log == log
        assert message.is_ack() == (kind == "ack")
        assert message.is_nack() == (kind == "nack")
        assert message.is_nonce() == (kind == "nonce")
        assert message.is_sha() == (kind in ("sha1", "sha256"))
        assert message.is_sha_1() == (kind == "sha1")
        assert message.is_sha_256() == (kind == "sha256")
        assert message.sha_version == sha_version
        if nonce is not None:
            assert message.nonce == nonce

    @pytest.mark.parametrize("raw", ["*98*0##", "*98*3##", "*98*9##"])
    def test_unsupported_sha_version_is_rejected(self, raw):
        with pytest.raises(InvalidSHAVersion):
            OWNMessage.parse(raw)

    @pytest.mark.parametrize("raw", ["garbage", "*98*X##"])
    def test_unrecognized_signaling_returns_none(self, raw):
        assert OWNMessage.parse(raw) is None


#==============================================================================================
# STATUS messages  (*WHO*WHAT[#param]*WHERE[...])
#==============================================================================================

class TestStatus:

    def test_basic_status(self):
        m = OWNMessage("*1*999*0##")
        assert m.is_valid is True
        assert m.is_event is True
        assert not m.is_command and not m.is_request and not m.is_translation
        assert m.who == 1
        assert m.where == "0"
        assert m._what == 999
        assert m._message_type == "STATUS"
        assert m._family == "EVENT"

    def test_what_1000_is_command_translation(self):
        m = OWNMessage("*1*1000*0##")
        assert m.is_translation is True
        assert m._family == "COMMAND_TRANSLATION"
        assert m._message_type == "STATUS"

    def test_status_with_params(self):
        m = OWNMessage("*1*999#1#2*0##")
        assert m._what == 999
        assert m._what_param == ["1", "2"]
        assert m._where == "0"
        assert m._where_param == []

    def test_status_without_params_yields_empty_lists(self):
        m = OWNMessage("*1*2*0##")
        assert m._what_param == []
        assert m._where_param == []


#==============================================================================================
# STATUS REQUEST messages  (*#WHO*WHERE[...])
#==============================================================================================

class TestStatusRequest:

    def test_basic_status_request(self):
        m = OWNMessage("*#1*0##")
        assert m.is_valid is True
        assert m.is_request is True
        assert m.who == 1
        assert m.where == "0"
        assert m._message_type == "STATUS_REQUEST"
        assert m._family == "REQUEST"

    def test_status_request_with_where_param(self):
        m = OWNMessage("*#1*0#5##")
        assert m._where_param == ["5"]


#==============================================================================================
# DIMENSION WRITING messages  (*#WHO*WHERE*#DIM[#param]*VAL...)
#==============================================================================================

class TestDimensionWriting:

    def test_basic_dimension_writing(self):
        m = OWNMessage("*#1*0*#3*1*2##")
        assert m.is_command is True
        assert m.who == 1
        assert m.where == "0"
        assert m.dimension == 3
        assert m._dimension_param == []
        assert m._dimension_value == ["1", "2"]
        assert m._message_type == "DIMENSION_WRITING"
        assert m._family == "COMMAND"

    def test_dimension_writing_with_params(self):
        m = OWNMessage("*#1*0*#3#7*1*2##")
        assert m._dimension_param == ["7"]
        assert m._dimension_value == ["1", "2"]

    def test_dimension_writing_single_value_no_params(self):
        m = OWNMessage("*#1*0*#3*1##")
        # split('#')[1:] of an empty string yields [], not None.
        assert m._dimension_param == []
        assert m._dimension_value == ["1"]


#==============================================================================================
# DIMENSION REQUEST messages  (*#WHO*WHERE?*[DIM])
#==============================================================================================

class TestDimensionRequest:

    def test_basic_dimension_request(self):
        m = OWNMessage("*#1*0*3##")
        assert m.is_request is True
        assert m.who == 1
        assert m.where == "0"
        assert m.dimension == 3
        assert m._message_type == "DIMENSION_REQUEST"
        assert m._family == "REQUEST"

    def test_dimension_request_group_where(self):
        m = OWNMessage("*#1*#5*3##")
        assert m.where == "#5"
        assert m.is_group is True
        assert m.group == 5


#==============================================================================================
# DIMENSION REQUEST REPLY messages  (*#WHO*WHERE?*[DIM[#param]]*VAL...)
#==============================================================================================

class TestDimensionRequestReply:

    def test_basic_reply(self):
        m = OWNMessage("*#1*0*3*1*2##")
        assert m.is_event is True
        assert m.dimension == 3
        assert m._dimension_param == []
        assert m._dimension_value == ["1", "2"]
        assert m._message_type == "DIMENSION_REQUEST_REPLY"
        assert m._family == "EVENT"

    def test_reply_with_params(self):
        m = OWNMessage("*#1*0*#3#7*1*2##")
        assert m._dimension_param == ["7"]
        assert m._dimension_value == ["1", "2"]


#==============================================================================================
# Properties: who / where / dimension / entity / unique_id
#==============================================================================================

class TestProperties:

    def test_who_property(self):
        assert OWNMessage("*1*2*0##").who == 1

    def test_where_property(self):
        assert OWNMessage("*1*2*42##").where == "42"

    def test_dimension_property(self):
        assert OWNMessage("*#1*0*3##").dimension == 3

    def test_entity_is_unique_id(self):
        m = OWNMessage("*1*2*42##")
        assert m.entity == m.unique_id == "1-42"

    def test_interface_from_where_param(self):
        # where_param '#4#7' -> ['4', '7']; second element is the bus interface
        m = OWNMessage("*#1*4#4#7##")
        assert m._where_param == ["4", "7"]
        assert str(m.interface) == "7"
        assert m.unique_id == "1-4#4#7"

    def test_interface_with_dimension_reply(self):
        # same shape but with a dimension reply appended
        m = OWNMessage("*#1*4#4#7*3##")
        assert str(m.interface) == "7"
        assert m.unique_id == "1-4#4#7"

    def test_interface_none_without_interface_param(self):
        m = OWNMessage("*#1*0*3##")
        assert m.interface is None
        assert m.unique_id == "1-0"

    def test_interface_none_when_no_extra_param_after_4(self):
        # `_where_param[0] == '4'` but no following element -> still None
        m = OWNMessage("*#1*4#4##")
        assert m.interface is None


#==============================================================================================
# Properties: general / group / area
#==============================================================================================

class TestWhereClassification:

    @pytest.mark.parametrize("raw", ["*#1*0*3##", "*#2*0*3##"])
    def test_general(self, raw):
        m = OWNMessage(raw)
        assert m.is_general is True
        assert m.is_group is False
        assert m.is_area is False

    def test_not_general_for_other_who(self):
        m = OWNMessage("*#15*0*3##")
        assert m.is_general is False

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("*#1*#5*3##", 5), ("*#2*#12*3##", 12)],
    )
    def test_group(self, raw, expected):
        m = OWNMessage(raw)
        assert m.is_group is True
        assert m.group == expected

    def test_group_raises_when_not_a_group(self):
        with pytest.raises(ValueError, match="not a group"):
            _ = OWNMessage("*#1*0*3##").group

    @pytest.mark.parametrize(
        ("where", "expected"),
        [("00", 0), ("1", 1), ("9", 9), ("100", 10)],
    )
    def test_area(self, where, expected):
        m = OWNMessage(f"*#1*{where}*3##")
        assert m.is_area is True
        assert m.area == expected

    def test_area_raises_when_not_an_area(self):
        with pytest.raises(ValueError, match="not an area"):
            _ = OWNMessage("*#1*42*3##").area


#==============================================================================================
# event_content
#==============================================================================================

class TestEventContent:

    def test_status_event_content(self):
        m = OWNMessage("*1*999#1#2*0##")
        content = m.event_content
        assert content["message"] == "*1*999#1#2*0##"
        assert content["family"] == "Event"
        assert content["type"] == "Status"
        assert content["who"] == 1
        assert content["where"] == "0"
        assert content["what"] == 999
        assert content["what parameters"] == ["1", "2"]

    def test_dimension_writing_event_content(self):
        m = OWNMessage("*#1*0*#3#7*1*2##")
        content = m.event_content
        assert content["family"] == "Command"
        assert content["type"] == "Dimension writing"
        assert content["dimension"] == 3
        assert content["dimension parameters"] == ["7"]
        assert content["dimension values"] == ["1", "2"]

    def test_status_request_event_content_with_where_params(self):
        m = OWNMessage("*#1*0#5##")
        content = m.event_content
        assert content["type"] == "Status request"
        assert content["where parameters"] == ["5"]

    def test_translation_family_label(self):
        m = OWNMessage("*1*1000*0##")
        assert m.event_content["family"] == "Command translation"


#==============================================================================================
# Internal parsing helpers
#==============================================================================================

class TestParsingHelpers:

    def test_group_caches_groupdict(self):
        m = OWNMessage("*1*2*0##")
        m._group_dict = None  # parsing during __init__ already populated it
        first = m._group("who")
        assert first == "1"
        assert m._group_dict is not None
        # second call uses the cache and returns the same value
        assert m._group("who") == first

    def test_group_returns_none_for_unknown_name(self):
        m = OWNMessage("*1*2*0##")
        assert m._group("no_such_group") is None

    @pytest.mark.parametrize(
        ("raw", "method"),
        [
            # STATUS_REQUEST regex has no what/dimension groups.
            ("*#1*0##", "_parse_what"),
            ("*#1*0##", "_parse_dimension"),
            # DIMENSION_REQUEST regex has no dimension param/value groups.
            ("*#1*0*3##", "_parse_dimension_param"),
            ("*#1*0*3##", "_parse_dimension_value"),
        ],
    )
    def test_parse_raises_when_group_missing(self, raw, method):
        m = OWNMessage(raw)
        with pytest.raises(ValueError):
            getattr(m, method)()


#==============================================================================================
# Message-type dispatch order (first matching regex wins)
#==============================================================================================

class TestDispatchOrder:

    def test_status_request_not_parsed_as_dimension_request(self):
        # "*#1*0##" matches both STATUS_REQUEST and DIMENSION_REQUEST patterns;
        # the first entry in _MESSAGE_TYPES must win.
        m = OWNMessage("*#1*0##")
        assert m._message_type == "STATUS_REQUEST"

    def test_explicit_match_argument_is_accepted(self):
        explicit = MSG_RE_STATUS.match("*1*2*0##")
        assert explicit is not None
        m = OWNMessage("*1*2*0##", match=explicit)
        assert m.is_valid is True
        assert m._message_type == "STATUS"