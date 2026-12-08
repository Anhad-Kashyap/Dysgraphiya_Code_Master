# Phone and tablet writing pad

This first version provides free writing, a live laptop preview, and recording.
Handwriting Quest tracing/copying rounds can use this input later; no diagnostic
scoring is implemented.

## Start

1. Install the updated dependencies using your app's Python environment:
   `python -m pip install -r requirements.txt`. QR generation is bundled in the
   dashboard and needs no additional Python package or internet connection.
2. Reopen the dashboard, enter or generate a User ID, then choose **Connect
   writing pad** in **Phone & Tablet Writing Pad**.
3. Put the laptop and mobile device on the same Wi-Fi, or connect the mobile
   device to the laptop's hotspot. Select the matching laptop address if it has
   several network adapters. Use **Refresh addresses** after enabling a hotspot.
4. Scan the QR code with the phone's camera. Alternatively, enter the full URL,
   including its `#` pairing code, in the mobile browser.
5. Write with a finger, active stylus, or mouse. **Stylus only** ignores touch
   events when a device reports the stylus as a pen. Passive capacitive styluses
   usually report touch and should leave this option unchecked.
6. Tap **Finish & sync to laptop** and wait for **All strokes saved on the
   laptop**, then close the connection on the laptop.

No mobile installation, cloud account, or internet connection is required after
setup. Keep the laptop app running and the mobile browser open during a session.
If Windows prompts, allow the app's Python executable on the private network.
Guest Wi-Fi, VPNs, or wireless client isolation can prevent a connection. The app
does not change firewall rules or hotspot settings automatically.

## Reliability and data

The phone batches events every 500 ms and retains an outbox in local browser
storage. Acknowledged events have been flushed to disk on the laptop. Retries use
monotonic sequence numbers to avoid duplicate recordings. New page sends a clear
event without deleting the previous writing from the recording. A short Wi-Fi
drop permits continued writing after initial pairing; reconnecting automatically
flushes pending events. A phone reload requires the laptop to be reachable to
load the page again. This is a browser pad, not an offline-installed PWA.

Only pending events are restored to the phone canvas on reload. Previously saved
strokes remain on the laptop. Browser storage must be available. The outbox is
bounded to about 12,000 events; writing pauses if storage or buffering is full.
Use **Download backup** to retain the events from the current browser visit and
any unsent events. A session has a 200,000-event server limit.

One device is accepted per session. To switch devices, finish and start a new
session. **End interrupted session** preserves received data but invalidates the
connection: download a phone backup first if strokes remain unsent. Closing the
laptop app also ends the session; only received data can be guaranteed saved.

Files are stored in `data_collection/writing_pad/<session-id>/`:

- `session.json`: original User ID, device/browser, UTC start/end times, status,
  coordinate convention, and event count.
- `events.jsonl`: append-only events with sequence, stroke ID, event kind
  (`down`, `move`, `up`, `cancel`, `clear`), normalized x/y, client timestamp in
  milliseconds, laptop receipt time, input type, and raw pen pressure/tilt.

User IDs are metadata, never file paths. Pen lifts and pauses can be derived from
the event stream; canceled strokes are distinct from normal pen lifts. Mouse and
touch pressure/tilt are null. Pen values may also be device defaults; nonzero
values are not proof of calibrated sensor support. Browser timestamps are not
synchronized with laptop timestamps and must not be used to claim network latency.

The receiver exposes only the three mobile assets and token-protected write
endpoints, with no file browsing or session-read endpoint. Each session has a new
random pairing link. It uses local HTTP; use it on a trusted private network and
do not port-forward it to the internet. Never share a pairing link publicly.

## Validation

Run `python -m unittest discover -s tests -p test_writing_pad.py` for validation,
duplicate retries, ordered batches, device pairing, storage failure, completion,
HTTP authentication, file isolation, and pairing URL checks. Build the dashboard
with `npm run build` from `frontend` after UI changes.

Browser verification covers pairing, a phone-width layout, drawing to the laptop,
network interruption/recovery, and finishing. Actual iOS/Android touch, active
stylus sensor readings, and a separate device over the user's Wi-Fi/hotspot still
require hardware testing.
