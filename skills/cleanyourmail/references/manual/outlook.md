# Manual guide: Outlook (Outlook.com, Hotmail, Live and Outlook on the web)

Use this when the computer route is blocked or the person prefers it. You (the agent) read each step
aloud, one at a time; the person clicks in Outlook in their web browser. This guide replaces the
Sieve rules file, which does not work on Outlook. Menus are named in words because this project has
no direct links for them.

Do not choose anything that deletes mail, in any step. Mail only moves, and every move
below can be moved back. Outlook shows Junk as "Junk Email".

Work or school account: the menus are almost the same, but your organization may hide some of them
(Sweep, Rules, Unsubscribe). If an option is missing, it was turned off for you. Do not try to get
around it; skip that step.

Wait for the person to say "done" before the next step.

## 5 minutes

1. Open a newsletter you do not want. If the top of the message shows an "Unsubscribe" link or
   button next to the sender, click it and confirm. If not, go to step 2.
   - What this does: asks that sender to stop mailing you.
   - How to undo it: unsubscribing cannot be undone from Outlook. If you change your mind, subscribe
     again on the sender's website.
2. Open a message that is clearly junk (not a newsletter you signed up for), click "Junk" in the
   toolbar and choose "Junk" (not "Phishing", unless it tries to steal your details).
   - What this does: moves it to "Junk Email" and tells Microsoft, so similar mail goes there.
   - How to undo it: open "Junk Email" in the left list, select the message, click "Not junk". This
     works only until Outlook empties Junk on its own.
3. In the inbox, tick the messages you have read and do not need there, then click "Archive" in the
   toolbar.
   - What this does: moves them to the "Archive" folder, out of the inbox.
   - How to undo it: open "Archive", select them, click "Move to" and choose "Inbox".

## 15 minutes

4. Make a folder: right-click "Folders" in the left list and choose "Create new folder". Name it
   `CleanYourMail` and press Enter. Right-click it, choose "Create new subfolder", and name it
   `Newsletters`.
   - What this does: makes a place to move newsletters to. It holds nothing yet.
   - How to undo it: nothing was moved, so there is nothing to put back. The new folder can stay.
5. Sweep one sender: click a message from that sender, click "Sweep" in the toolbar, and choose the
   option that moves all messages from that sender to a folder. Pick `CleanYourMail/Newsletters`.
   If Sweep also offers to move future messages from that sender, you may accept; that is a rule
   for new mail.
   - Do not choose any Sweep option that deletes messages, including the ones that act on
     messages older than some number of days. Only choose the options that move.
   - What this does: moves every message from that sender to the folder you picked.
   - How to undo it: open the folder, select the messages from that sender (or the box at the top
     of the list if the folder holds only them), click "Move to" and choose "Inbox". If you accepted
     the future-messages option, switch that rule off as in step 6.
6. Make one rule for new mail per folder: click the gear (Settings), "Mail", "Rules", "Add new
   rule". Name it after the folder (for example `CleanYourMail/Newsletters`). Under the condition
   choose "From" and add every sender address that went to that folder (the box takes several).
   Under the action choose "Move to" and pick that folder. Click "Save". Repeat for each folder.
   - Do not choose any rule action that deletes mail. Only "Move to".
   - What this does: new mail from those senders goes to the folder. It does not move mail already
     in the inbox; use step 5 for that.
   - How to undo it: in Settings, "Mail", "Rules", switch the rule off with its switch, or use the
     icon at the right of the rule that removes it. That removes only the rule; mail already in the
     folder stays there (move it back as in step 5).

## Advanced

7. Add a sender to a rule later: in Settings, "Mail", "Rules", click the rule's edit icon, add the
   address to its "From" condition, and save.
   - What this does: new mail from that sender also goes to the rule's folder.
   - How to undo it: edit the rule again and remove that address, or switch the rule off as in
     step 6.
8. Protect an important sender: click the gear, "Mail", "Junk email", and under "Safe senders and
   domains" click "Add", type the bank's or doctor's address, and save.
   - What this does: mail from that address is not put in Junk Email.
   - How to undo it: come back to the same list and remove that address.
9. Quiet the inbox: click the gear, "Mail", "Layout", and under "Focused Inbox" choose "Sort
   messages into Focused and Other". Save.
   - What this does: Outlook shows likely-important mail on the "Focused" tab and the rest on "Other".
   - How to undo it: choose the option that does not sort messages, in the same place.
