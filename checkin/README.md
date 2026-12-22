# Grotto Check-in

Separate from the Nice List. Two iPads, one link: https://blevo66.github.io/santa-nice-list/checkin/

- **Elf HQ:** search the booker's surname or booking number, tick the children, check them in.
  "+ Booked on the day" adds walk-up bookings; "Quick add" is name only, for when it's busy.
- **Grotto:** each family in the village by booker name, with a chime for each new arrival. Listed in **due order**:
  - booked families are due at their slot, or 5 minutes after they arrive, whichever is later (so a family booked for 2:00 who turns up at 2:20 is due 2:25 and doesn't jump the queue – tagged **Late**);
  - families with no slot today (Quick add, Booked on the day, or booked for another day) are due 10 minutes after they arrive, rounded up to the next 5 minutes (arrive 2:02 → due 2:15) – tagged **On the day**;
  - colours and "min left" count from the due time.
  - **Running behind** (Elf HQ, under the tabs): ±5 min. Moves every due time back so the screen isn't all red, and Elf HQ shows an orange "Grotto is running N min behind" banner so elves can tell families. Order doesn't change. Lasts for the day.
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

## TV screen (calling groups up)
- On the TV's web browser open the same link, pick **TV screen** and type the room code. Tap **Tap to start** once (turns on the bell).
- The grotto iPad's **📣 Call** button puts a group up on the TV: a full-screen pop-up for 10 seconds with a bell, then it stays under "Now calling" until the grotto taps **They're in**. **Call again** re-announces.
- The TV also shows the next 5 groups ("Coming up"). Name style (bottom of the TV screen): "The Smith Group" (default), "Sarah S." or the children's names.
- Elf HQ shows "Called up at …" on that group. The timings download includes the called time.

## Village TVs (video loop)
The **TV screen** option is the main call-up screen and is unchanged.
**Village TV** is for the extra screens in the village: `checkin/tv/loop.mp4` loops full-screen with a "Now calling" strip along the bottom, and the big "Santa is ready for…" pop-up still comes up over it when the grotto presses Call. Log each village screen in as Village TV with the same room code; they all show the same thing.
To change the video, upload a new file named exactly `loop.mp4` into `checkin/tv/` on github.com (replace the old one). Village TVs pick it up within ~5 minutes. Keep it an H.264 MP4, 1080p or lower, under 25 MB (GitHub's web upload limit). It plays muted.

## One control iPad (from 19 Dec)
- **Elf HQ** does everything: checks families in, **📣 Call** (puts them on the TVs and Santa's screen), **They're in**. Its list is in going-in order with the next group marked NEXT.
- **Grotto iPad** sits on a stand as **Santa's list**: when a group is called it pops up full screen for 10 seconds with a chime, showing each child's name, age and wish; then it stays on screen, with the previous group below and who's next in the queue. "Show the full list" gives the old grotto list with back-up buttons.
