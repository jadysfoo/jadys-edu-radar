# Library and updates

Save opaque repository IDs and optional user-selected folders or tags in the host's private store. Resolve current details on view and allow remove, rename or export to the user. A local host with Python can use scripts/library.py. Use its help for commands. If persistence is unavailable, maintain a session list with a copyable export and disclose its lifetime.

Subscriptions store a name, explicit search filters and last seen report timestamp privately. On creation start at the current manifest version. On later checks enumerate manifest.history entries newer than the cursor, fetch each report, union added_ids and updated_ids separately, and filter against current records. Include only active matches. Show “今日暂无符合条件的新资源” when none qualify. Move the cursor only after delivering/acknowledging the report. Never count an old discovery or a changed score as new. A gap in retained history calls for a dated resync note.

For automation ask whether the user authorizes a 24-hour scheduled check. Verify the task exists, report its ID or host confirmation, and expose a cancel route. If unavailable or declined, check on the next request. Central GitHub updates do not imply personal notifications.
