from .own_command import OWNCommand

class OWNDryContactCommand(OWNCommand):
    WHO = 25

    @classmethod
    def status(cls, where):
        message = cls(f"*#25*{where}##")
        message._human_readable_log = f"Requesting dry contact {where} status."
        return message
