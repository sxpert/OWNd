from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from collections.abc import Callable
from re import Pattern, Match

from .own_message_regexp import (
    MSG_RE_ACK,                    
    MSG_RE_NACK,                   
    MSG_RE_COMMAND_SESSION,        
    MSG_RE_EVENT_SESSION,          
    MSG_RE_NONCE,                  
    MSG_RE_SHA,                    
    MSG_RE_STATUS,                 
    MSG_RE_STATUS_REQUEST,         
    MSG_RE_DIMENSION_WRITING,      
    MSG_RE_DIMENSION_REQUEST,      
    MSG_RE_DIMENSION_REQUEST_REPLY,
)

#==================================================================================================
#
# Regular expressions for messages
#
#==================================================================================================

from .own_signaling import OWNSignaling
from .own_event import OWNEvent
from .own_command import OWNCommand

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .own_message import OWNMessage

_MESSAGE_TYPES: list[
                        tuple[ 
                                Pattern[str], 
                                type[OWNMessage] | Callable[[str, Match[str]], OWNMessage]
                             ]
                    ] = [
    ( MSG_RE_ACK,                     OWNSignaling.own_sig_ack,             ),
    ( MSG_RE_NACK,                    OWNSignaling.own_sig_nack,            ),
    ( MSG_RE_COMMAND_SESSION,         OWNSignaling.own_sig_command_session, ),
    ( MSG_RE_EVENT_SESSION,           OWNSignaling.own_sig_event_session,   ),
    ( MSG_RE_NONCE,                   OWNSignaling.own_sig_nonce,           ),
    ( MSG_RE_SHA,                     OWNSignaling, ),
    ( MSG_RE_STATUS,                  OWNEvent,     ),
    ( MSG_RE_STATUS_REQUEST,          OWNCommand,   ),
    ( MSG_RE_DIMENSION_WRITING,       OWNCommand,   ),
    ( MSG_RE_DIMENSION_REQUEST,       OWNEvent,     ),
    ( MSG_RE_DIMENSION_REQUEST_REPLY, OWNCommand,   ),
]

#==================================================================================================
#
# Factory function
#
#==================================================================================================

def message_factory(data: str) -> OWNMessage | None:
    logger.warning(f"message_factory('{data}')")
    for _re, _call in _MESSAGE_TYPES:
        _m: Match[str] | None = _re.match(data)
        if _m is not None:
            return _call(data, _m)
    return None

    # if (
    #     MSG_RE_ACK.match(data)
    #     or MSG_RE_NACK.match(data)
    #     or MSG_RE_COMMAND_SESSION.match(data)
    #     or MSG_RE_EVENT_SESSION.match(data)
    #     or MSG_RE_NONCE.match(data)
    #     or MSG_RE_SHA.match(data)
    # ):
    #     return OWNSignaling(data)
    # elif MSG_RE_STATUS.match(data) or MSG_RE_DIMENSION_REQUEST_REPLY.match(data):
    #     logger.warning(f"OWNEvent({data})")
    #     return OWNEvent.parse(data)
    # elif (
    #     MSG_RE_STATUS_REQUEST.match(data)
    #     or MSG_RE_DIMENSION_REQUEST.match(data)
    #     or MSG_RE_DIMENSION_WRITING.match(data)
    # ):
    #     logger.warning(f"OWNCommand({data})")
    #     return OWNCommand.parse(data)

    # return None
