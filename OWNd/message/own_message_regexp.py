from re import (
    Pattern, 
    compile as C 
)

P = Pattern[str]

#==================================================================================================
#
# Regular expressions for messages
#
#==================================================================================================

#  *#*1##
MSG_RE_ACK:                     P = C(r"^\*#\*1##$")  

#  *#*0##
MSG_RE_NACK:                    P = C(r"^\*#\*0##$")  

#  *99*0##
MSG_RE_COMMAND_SESSION:         P = C(r"^\*99\*0##$")  

#  *99*1##
MSG_RE_EVENT_SESSION:           P = C(r"^\*99\*1##$")  

#  *#123456789##
MSG_RE_NONCE:                   P = C(r"^\*#(?P<nonce>\d+)##$")  

#  *98*SHA##
MSG_RE_SHA:                     P = C(r"^\*98\*(?P<sha_type>\d)##$")  

#  *WHO*WHAT*WHERE##
MSG_RE_STATUS:                  P = C(r"^\*(?P<who>\d+)\*(?P<what>\d+)(?P<what_param>(?:#\d+)*)\*(?P<where>\*|#?\d+)(?P<where_param>(?:#\d+)*)##$")  

#  *#WHO*WHERE
MSG_RE_STATUS_REQUEST:          P = C(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)(?P<where_param>(?:#\d+)*)##$")  

#  *#WHO*WHERE*#DIMENSION*VAL1*VALn##
# in some cases there is no where, for example, when gateway sends time / date data
MSG_RE_DIMENSION_WRITING:       P = C(r"^\*#(?P<who>\d+)\*(?P<where>#?\d*)?(?P<where_param>(?:#\d+)*)?\*#(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  

#  *#WHO*WHERE*DIMENSION##
MSG_RE_DIMENSION_REQUEST:       P = C(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*(?P<dimension>\d+)##$")  

#  *#WHO*WHERE*DIMENSION*VAL1*VALn##
MSG_RE_DIMENSION_REQUEST_REPLY: P = C(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  
