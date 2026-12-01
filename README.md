# MediMitra demo

A clickable demo of MediMitra, WhatsApp appointment booking for hospitals, to show doctors and
hospital owners how it works. A patient books on a simulated WhatsApp chat, and the reception,
doctor and admin screens update at once.

Everything in it is made up: the hospital, doctors, patients, phone numbers and money. Nothing is
sent on WhatsApp and no payment is taken. The real product lives in the separate `medimitra` repo;
this demo copies its chat steps and wording but shares no code or data with it.

## Run it

Needs Python 3.9 or newer, nothing to install.

```bash
python3 app.py
```

Open http://localhost:8000 on the laptop. The terminal also prints an address like
`http://192.168.1.20:8000/#chat`: open that on a phone on the same Wi-Fi, and the phone becomes the
patient's WhatsApp while the laptop shows the hospital screens. Every screen connected to the
server shares one demo hospital.

You can also just open `static/index.html` in a browser. It then runs on its own in that one tab.

Handy links: `#chat`, `#reception`, `#doctor`, `#admin` open that view directly.

## A five-minute walkthrough for a doctor

1. **Book on WhatsApp.** On the phone, tap *Hi*, then *Book appointment*. Pick a department, a
   doctor, a day and a time; choose *Myself*, type a name and age, and pick *Pay online now* or
   *Pay at hospital*. Confirm. The patient gets an appointment number and a token.
2. **Pay online.** If you chose online, tap the payment link and *Pay*. The slot was held until
   then; unpaid holds are released after 15 minutes of demo time.
3. **Reception sees it.** On *Reception* the booking is already in the queue, marked *demo phone*.
   Tap *Check in*: the phone gets "You're checked in, token 12, 3 patients ahead of you".
4. **The doctor calls them in.** On *Doctor*, pick the same doctor and tap *Call next patient*
   until it's the demo patient: the phone gets "Token 12, it's your turn, please go to Room 201".
   *Running late?* messages everyone still waiting.
5. **Reschedule or cancel from the chat.** *My appointments* lists bookings with *Reschedule* and
   *Cancel*. Changes close 60 minutes before the slot.
6. **Walk-ins.** *Scan with the demo phone* on Reception (or the *Scan walk-in QR* chip) books a
   visit for today without queueing at the desk.
7. **The owner's view.** *Admin* shows the whole hospital: patients by hour, each doctor's day,
   money online and at the counter, refunds owed, and the coming days. *On leave today* cancels a
   doctor's remaining patients and tells each one on WhatsApp. *Fee at booking* switches between
   letting the patient choose, online only, and at the hospital only.

*+30 min* moves the demo clock on (reminders go out an hour before a slot). *Reset demo* (tap
twice) starts a fresh sample day.

## What's in here

| Path | What |
| --- | --- |
| `static/index.html` | The whole demo: chat engine, hospital screens, sample data. No build step. |
| `app.py` | A small Python server (standard library only) that serves the page and keeps one shared copy of the demo so several screens stay in step. |
| `docs/index.html` | The same page as a standalone file for GitHub Pages. Refresh it after editing `static/index.html` with `python3 app.py --build-pages`. |
| `tests/test_app.py` | Tests for the server: `python3 -m unittest discover -s tests` |

## Shown in the demo but not in the real product yet

- WhatsApp messages for check-in, "it's your turn", "you're next" and "doctor running late".
  The real product sends booking, payment, reminder, cancellation and hold-expiry messages.
