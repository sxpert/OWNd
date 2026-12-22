# OWNd drop-in replacement for MyHOME

Target: replace the OWNd installed on snail without modifying the existing
`custom_components/myhome` integration or its configuration. The compatibility
baseline is the OWNd and MyHOME currently installed on snail; retain existing
public behavior as well as fixing the reconnect failures.

## Restore the public API

- [ ] Restore `OWNd.connection` exports: `OWNGateway`, `OWNSession`,
  `OWNEventSession` and `OWNCommandSession`. Preserve legacy positional and
  keyword constructor arguments, including `gateway` and `logger`, while
  retaining the new implementation internally.
- [ ] Re-export the legacy classes and constants from `OWNd.message`. Include
  every name imported by MyHOME's gateway, config, light, switch, cover,
  binary sensor, sensor and climate modules, including `MESSAGE_TYPE_*` and
  `CLIMATE_MODE_*`. Preserve class identity and inheritance for `isinstance`
  checks; do not create duplicate class definitions.
- [ ] Restore `OWNMessage.parse` and `OWNEvent.parse` and preserve
  `OWNCommand.parse`, including their legacy return types and handling of
  invalid, unknown, signaling and command frames. Verify constructors,
  `is_valid`, `str(message)`, event properties, `entity`, `unique_id`,
  `event_content` and human-readable logs against the installed version.
- [ ] Preserve `OWNGateway` and discovery interfaces, dictionary keys and
  configuration-flow results. Fix `find_gateways()` merging the
  `DiscoveryInfo` dataclass into a dictionary, and test discovery, no gateway,
  configured address and port, and connection-test result dictionaries.

## Restore message and session behavior

- [ ] Make `OWNEventSession.get_next()` return parsed legacy `OWNMessage`
  subclasses, with the established raw-string/`None` fallback, rather than
  returning every frame as a string. Check lighting, automation, heating,
  energy, dry-contact, AUX, CEN and gateway events and their plugin-visible
  properties.
- [ ] Accept both legacy `OWNCommand` objects and strings in command sessions;
  serialize commands before writing. Verify command builders and responses,
  ACK/NACK, status requests and the custom `send_message` service.
- [ ] Fix missing imports and constants in the split command modules. In the
  current checkout `OWNHeatingCommand.set_mode()` raises `NameError` for `re`,
  and `OWNGatewayCommand.get_timezone_info()` raises `NameError` for `pytz`.
  Exercise heating commands and gateway time synchronization end to end.
- [ ] Compare legacy and new parsing on representative frames, especially
  zero-valued WHO/dimension/WHAT fields, optional fields, interface and area
  addresses, and invalid input. Preserve existing entity IDs and event payloads
  so Home Assistant entities and automations do not change unexpectedly.

## Reconnection and lifecycle

- [ ] Recover event and command sessions from EOF, resets, refusal, timeouts
  and other transient socket errors without busy loops or recursive retries.
  Close stale streams, use capped backoff and timeouts for connection and
  negotiation, and propagate cancellation. Do not treat an idle event stream as
  dead without a supported liveness mechanism.
- [ ] Check negotiation results before declaring a session usable. Surface
  authentication errors distinctly, release streams on failure and ensure the
  legacy MyHOME listener and sender continue or fail visibly rather than
  silently using a stale connection.
- [ ] Define safe command retry behavior: an interrupted acknowledgement does
  not prove the gateway failed to execute the command. Do not silently replay
  non-idempotent commands or report failed sends as successful.
- [ ] Check recovery of state and subscriptions after an outage. Identify
  which refreshes OWNd can perform independently and which require MyHOME
  changes; do not assume events missed during disconnection can be recovered.

## Verification and rollout

- [ ] Add compatibility tests using the installed legacy API and MyHOME's
  actual imports and calls. Cover parsing and payloads, command serialization,
  discovery, configuration flow, reconnection, failed negotiation,
  cancellation and cleanup. Existing `tests/test_own_message.py` primarily
  covers the new base-message parser.
- [ ] Test a built wheel in a clean environment against the existing MyHOME
  integration and Home Assistant's supported Python version; verify that no
  files from the older OWNd installation mask missing modules.
- [ ] Test with a simulated gateway before a controlled snail deployment; verify
  entity updates, actions, reconnect after a gateway restart, and recovery
  after an extended outage. Keep a tested rollback to the installed OWNd.
- [ ] Publish and pin the tested commit or release. MyHOME's GitHub Actions
  hassfest check rejects spaces in its Git requirement; use a compatible
  requirement spelling. Home Assistant's installed-package check currently
  ignores Git origin and revision, so changing the manifest alone may not
  replace an already installed OWNd.
