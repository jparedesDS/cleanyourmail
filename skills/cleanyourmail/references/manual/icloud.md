# Manual guide: iCloud Mail

Use this when the computer route is blocked or the person prefers it. You (the agent) read each step
aloud, one at a time; the person clicks in iCloud Mail (Mail on the iCloud website) in their web
browser. Menus are named in words because this project has no direct links for them.

Do not choose anything that deletes mail, in any step. Mail only moves, and every move
below can be moved back. iCloud calls Junk "Junk".

Wait for the person to say "done" before the next step. If their screen looks different, ask what
they see; the website and the Mail app on an iPhone, iPad or Mac differ a little.

## 5 minutes

1. Open a newsletter you do not want. If Mail shows an "Unsubscribe" banner at the top of the
   message (the Mail app on an iPhone, iPad or Mac does for many senders), click it and confirm. If
   not, go to step 2.
   - What this does: asks that sender to stop mailing you.
   - How to undo it: unsubscribing cannot be undone from Mail. If you change your mind, subscribe
     again on the sender's website.
2. Select a message that is clearly junk (not a newsletter you signed up for) and choose "Mark" or "More" and then "Move to
   Junk".
   - What this does: moves it to the Junk folder and teaches iCloud to catch similar mail.
   - How to undo it: open "Junk", select the message and choose "Mark" or "More" and then "Move to Inbox". This works only until iCloud empties Junk on its own.
3. Select messages you have read and do not need in the inbox and choose "Move" or "More" and then "Archive".
   - What this does: moves them to the "Archive" folder, out of the inbox.
   - How to undo it: open "Archive", select them and move them to the inbox.

## 15 minutes

4. Make a folder: in the left list, click the "Add Folder" button next to "Folders". Name it `CleanYourMail`.
   - What this does: makes a place to move newsletters to. It holds nothing yet.
   - How to undo it: nothing was moved, so there is nothing to put back. The new folder can stay.
5. Move the old mail from one sender: type the sender's name in the search box and press Enter.
   Click the first result, press Ctrl+A (on a Mac, Command+A) to select the results, check them,
   and drag them to `CleanYourMail`, or click "Move" (the folder icon) in the toolbar.
   - What this does: moves the messages that match the search into the folder.
   - How to undo it: open `CleanYourMail`, select those messages and move them to the inbox.
6. Make a rule for new mail: click the Settings button at the top of the Mailboxes list, choose "Settings", then
   "Rules" in the sidebar and the Add button at top right. Name the rule. Under "Message" set the
   condition to the sender's address, and under "Action" choose to move to the folder
   `CleanYourMail`. Click "Add". New rules can take up to 15 minutes to work.
   - What this does: new mail from that sender goes to the folder. It does not move mail already
     in the inbox; use step 5 for that.
   - How to undo it: open the same "Rules" page, select the rule and use its remove button (iCloud has no
     off switch). That affects only the rule; mail already in the folder stays (move it back as
     in step 5).

## Advanced

7. Sort a whole company: make a rule as in step 6, but choose the condition that matches
   part of an address and type the part after the at-sign, for example `@news.example.com`.
   - What this does: new mail from every address at that domain goes to the folder.
   - How to undo it: remove the rule as in step 6.
8. Check what iCloud caught: open "Junk" once a week and look. Move anything you want back to the
   inbox.
   - What this does: brings wrongly caught mail back and teaches iCloud.
   - How to undo it: move the message to Junk again.

References: Checked against official help pages on 2026-11-30:
https://support.apple.com/guide/icloud/mm6b1a3f8a/icloud (rules),
https://support.apple.com/guide/icloud/organize-email-with-folders-mm6b1a6730/icloud (Add Folder, Move),
https://support.apple.com/guide/icloud/manage-junk-mail-mm6b1a2ced/icloud (Mark, More, Move to Junk, Move to Inbox),
https://support.apple.com/guide/icloud/archive-email-mm6b1a18bd/icloud (Archive).
Not found: an "Unsubscribe" banner on iCloud.com (only claimed for the Mail app), and the condition wording for matching
part of an address.
