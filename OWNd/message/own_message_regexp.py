from re import Pattern, compile

#==================================================================================================
#
# Regular expressions for messages
#
#==================================================================================================

#  *#*1##
MSG_RE_ACK:                     Pattern[str] = compile(r"^\*#\*1##$")  

#  *#*0##
MSG_RE_NACK:                    Pattern[str] = compile(r"^\*#\*0##$")  

#  *99*0##
MSG_RE_COMMAND_SESSION:         Pattern[str] = compile(r"^\*99\*0##$")  

#  *99*1##
MSG_RE_EVENT_SESSION:           Pattern[str] = compile(r"^\*99\*1##$")  

#  *#123456789##
MSG_RE_NONCE:                   Pattern[str] = compile(r"^\*#(?P<nonce>\d+)##$")  

#  *98*SHA##
MSG_RE_SHA:                     Pattern[str] = compile(r"^\*98\*(?P<sha_type>\d)##$")  

#  *WHO*WHAT*WHERE##
MSG_RE_STATUS:                  Pattern[str] = compile(r"^\*(?P<who>\d+)\*(?P<what>\d+)(?P<what_param>(?:#\d+)*)\*(?P<where>\*|#?\d+)(?P<where_param>(?:#\d+)*)##$")  

#  *#WHO*WHERE
MSG_RE_STATUS_REQUEST:          Pattern[str] = compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)(?P<where_param>(?:#\d+)*)##$")  

#  *#WHO*WHERE*#DIMENSION*VAL1*VALn##
MSG_RE_DIMENSION_WRITING:       Pattern[str] = compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*#(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  

#  *#WHO*WHERE*DIMENSION##
MSG_RE_DIMENSION_REQUEST:       Pattern[str] = compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*(?P<dimension>\d+)##$")  

#  *#WHO*WHERE*DIMENSION*VAL1*VALn##
MSG_RE_DIMENSION_REQUEST_REPLY: Pattern[str] = compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  
