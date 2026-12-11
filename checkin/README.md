# Grotto Check-in

Separate from the Nice List. Two iPads, one link: https://blevo66.github.io/santa-nice-list/checkin/

- **Elf HQ:** search the booker's surname or booking number, tick the children, check them in.
  "+ Booked on the day" adds walk-up bookings; "Quick add" is name only, for when it's busy.
- **Grotto:** each family in the village by booker name, in arrival order, with a chime for each new arrival.
  Tap a family to see the children's names, ages and wishes; press **They're in** when they go in to Santa.

## How the bookings get there (like the Nice List's names.json)
`bookings.enc.json` is built from the DigiTickets and Vennersys exports with
`CHECKIN_CODE='<room code>' python3 tools/build_checkin_bookings.py <Event_Bookings.xlsx> <Bookings_By_Day_Detail.xlsx>`
and committed here. It holds booker name, children's names, ages, wishes, date, slot and booking number, nothing else
(no addresses, phones, emails or payments), and it's **locked with the room code** (AES-256-GCM, key from the code via PBKDF2),
so the public file is unreadable without it. Child IDs come from the booking, so rebuilding from newer exports keeps them stable.

## Between the iPads
ntfy.sh, a free relay. Every message is locked with the same key, and the relay room name is a hash of the code,
so the relay never sees names, ages, wishes or the code.

## Room code
At least 6 letters and numbers, the same on both iPads. It connects them **and** unlocks the bookings, so a new code means
rebuilding `bookings.enc.json` with it. Keep it on the iPads; don't post it anywhere public.

## Installing on the iPads
Open the link in **Safari**, tap **Share > Add to Home Screen**, then open it **from the home-screen icon** and do the setup there
(which iPad, room code). On iPad, the home-screen version keeps its own settings, separate from Safari.
