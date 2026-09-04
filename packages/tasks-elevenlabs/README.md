# render-lab-tasks-elevenlabs

Twelve ElevenLabs voice, audio and dubbing tasks, with raw injectable async
implementations in `render_lab_tasks_elevenlabs.tasks`. The root is inert.

## Environment

`ELEVENLABS_API_KEY` is required lazily for vendor requests. Source downloads use
only source headers; signed PUT destinations use only destination headers.

## Media and polling

Audio outputs are bounded base64 (at most 1 MiB) or an uploaded reference to a
signed PUT destination. Streams stop immediately upon exceeding their byte limit.
Inline media and destination contracts are validated; invalid byte budgets fail.
Dubbing URL inputs are passed to ElevenLabs directly, matching TS, so source headers
and maxSourceBytes cannot constrain that server-side download. Use an inline source
when local validation is required. Await checks status once and polls through the
durable retry policy. Deletes converge on 404. Vendor HTTP retries are disabled.
Live verification requires a disposable voice/dubbing project and remains pending.

The pinned TS SDK ignores `listVoices.search`; this port preserves that behavior.
Destination validation happens before audio generation, and transport failures do
not expose signed destination URLs. See ADR-0016.
