# Manual guide: Gmail

Use this when the computer route is blocked or the person prefers it. You (the agent) read each step
aloud, one at a time; the person clicks in Gmail in their web browser. Menus are named in words
because this project has no direct links for them.

Do not choose anything that deletes mail, in any step. Mail only moves, and every move
below can be moved back. Gmail shows Junk as "Spam".

Wait for the person to say "done" before the next step. If their screen looks different, ask what
they see; Gmail changes its menus often.

## 5 minutes

1. Open a newsletter you do not want. At the top, next to the sender's name, click "Unsubscribe" if
   Gmail shows it, then confirm. If it is not there, go to step 2.
   - What this does: asks that sender to stop mailing you, using the sender's own unsubscribe
     address.
   - How to undo it: unsubscribing cannot be undone from Gmail. If you change your mind, subscribe
     again on the sender's website.
2. Open a message that is clearly spam (not a newsletter you signed up for) and click "Report spam"
   (the stop-sign icon in the toolbar above the message).
   - What this does: moves it to Spam and tells Google it is spam, so similar mail goes there.
   - How to undo it: open "Spam" in the left list (under "More" if you do not see it), open the
     message, click "Not spam". This works only until Gmail empties Spam on its own.
3. In the inbox, tick the small boxes next to messages you have read and do not need in the inbox,
   then click "Archive" (the box-with-arrow icon).
   - What this does: takes them out of the inbox. They stay in "All Mail" and can be searched.
   - How to undo it: click "More" in the left list, open "All Mail", tick them, click "Move to
     Inbox".

## 15 minutes

4. In the search box at the top, type `category:promotions older_than:30d` and press Enter. Tick the
   box at the top-left of the list. If Gmail shows "Select all conversations that match this
   search", click it. Check that the list looks right, then click "Archive".
   - What this does: archives every promotion older than 30 days. Nothing is removed; it only
     leaves the inbox.
   - How to undo it: open "All Mail", search the same words, tick them, click "Move to Inbox". This
     also moves back promotions you had archived earlier, so look before you click.
5. To sort one sender: open a message from them, click the three dots at the top of the message and
   choose "Filter messages like this". Click "Create filter". Tick "Skip the Inbox (Archive it)" and
   "Apply the label", then "New label" and name it `CleanYourMail/Newsletters`. Leave "Also apply
   filter to matching conversations" unticked at first. Tick nothing else.
   Click "Create filter".
   - What this does: from now on, mail from that sender skips the inbox and gets the label. Unticked,
     it affects new mail only; ticking "Also apply filter to matching conversations" sorts the
     existing mail from that sender too.
   - How to undo it: remove the filter. Click the gear, "See all settings", "Filters and Blocked
     Addresses", and use the link on the filter's row that removes it. That removes only the rule,
     not any mail. Mail already labelled stays labelled: open the label, tick the messages, click
     "Move to Inbox", and take the label off them.
6. Click the gear, "See all settings", then the "Inbox" tab. Make sure "Inbox type" is "Default",
   and tick "Promotions", "Social" and "Updates" under categories. Click "Save Changes" at the
   bottom.
   - What this does: Gmail sorts new mail into tabs, so promotions stop mixing with personal mail.
   - How to undo it: come back to the same page, untick the categories and save.

## Advanced

7. Make one filter for several senders: click the options icon at the right end of the search box,
   in "From" type `a@example.com OR b@example.com` (use the real addresses), click "Create filter"
   and choose the same options as step 5.
   - What this does: one rule sorts new mail from all those senders into the same label.
   - How to undo it: remove the filter as in step 5.
8. Protect an important sender: in the options at the right of the search box, type the bank's or
   the doctor's address in "From", click "Create filter", tick "Never send it to Spam" and click
   "Create filter".
   - What this does: Gmail never puts mail from that address in Spam.
   - How to undo it: remove the filter as in step 5.
9. If you already made a filter file on your computer with this tool, import it: gear, "See all
   settings", "Filters and Blocked Addresses", "Import filters", choose the file, review each
   filter, and create them.
   - What this does: adds the filters from the file you chose. They affect new mail only.
   - How to undo it: remove each of those filters as in step 5.
